"""Dub pilot: generate Mandarin lines with CosyVoice 3 (MLX), pick the best take, fit it to the slot, mix.

Run with work/audio/dub/mlx-env/bin/python work/dub/dub.py [gen|pick|mix|all]
  gen   two or three takes per line into work/audio/dub/takes/ (skips takes that exist)
  pick  transcribe takes with Whisper, score accuracy and length fit, write work/dub/picks.tsv
  mix   time-fit and level-match the picks, rebuild the 5.1 mix and render preview MP4s
Heavy files live in work/audio/dub/ (gitignored).
"""
import json, os, subprocess, sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "work" / "audio" / "dub"
SCRIPT = ROOT / "work" / "dub" / "script.tsv"
PICKS = ROOT / "work" / "dub" / "picks.tsv"
FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FILM = ROOT / "You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv"
SCENES = {"s1": (2025.0, 48.0, 0.8), "s2": (5427.0, 49.0, 0.0), "s3": (7797.0, 65.0, 0.0)}  # start, length, preview trim
MODEL = "mlx-community/Fun-CosyVoice3-0.5B-2512-fp16"
STT = "mlx-community/whisper-large-v3-turbo"
DUB_GAIN = 0.68  # voiced-sample matching runs ~3.3 dB hot vs the original mix (EBU R128 check)
IA = "You are a helpful assistant. "
STYLE = {
    "calm": IA + "请用平静、自然的语气说。",
    "earnest": IA + "请用真诚、认真的语气说。",
    "soft": IA + "请用轻柔、有点犹豫的语气说。",
    "firm": IA + "请用强硬、不耐烦、压着怒气的语气说。",
    "angry": IA + "请用愤怒、激动、带攻击性的语气说。",
    "agitated": IA + "请用急切、有点激动的语气说。",
}


def lines():
    out = []
    for l in SCRIPT.read_text().splitlines():
        if not l.strip() or l.startswith("#"):
            continue
        sc, i, spk, a, b, style, zh = l.split("\t")
        out.append(dict(scene=sc, id=i, spk=spk, a=float(a), b=float(b), style=style, zh=zh))
    return out


RETRY = set()
_rf = ROOT / "work" / "dub" / "retry.txt"
if _rf.exists():
    RETRY = {tuple(l.split()) for l in _rf.read_text().splitlines() if l.strip()}


def takes_for(ln):
    """(name, instruct) per take: cross-lingual always, instruct when the style has one, extra sample for shouting."""
    ins = STYLE[ln["style"]]
    base = [("x0", None), ("i0", ins), ("i1", ins), ("i2", ins)]
    return base + [(f"r{k}", ins) for k in range(4)] if (ln["scene"], ln["id"]) in RETRY else base


def gen():
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    m = load_model(MODEL)
    (W / "takes").mkdir(exist_ok=True)
    refs = {}
    for ln in lines():
        if ln["spk"] not in refs:
            x, sr = sf.read(W / "refs" / f"{ln['spk']}.wav")
            refs[ln["spk"]] = mx.array(x.astype(np.float32))
        for name, ins in takes_for(ln):
            p = W / "takes" / f"{ln['scene']}_{ln['id']}_{name}.wav"
            if p.exists():
                continue
            mx.random.seed(abs(hash((ln["scene"], ln["id"], name))) % (2**31))
            kw = dict(text=ln["zh"], ref_audio=refs[ln["spk"]], stt_model=None, verbose=False)
            if ins:
                kw["instruct_text"] = ins
            audio = np.concatenate([np.array(r.audio) for r in m.generate(**kw)])
            sf.write(p, audio, m.sample_rate)
            print(p.name, round(len(audio) / m.sample_rate, 2), "s", flush=True)


def trimmed_len(x, sr, db=-40):
    """Length in seconds between the first and last sample above db relative to peak."""
    env = np.abs(x)
    thr = env.max() * 10 ** (db / 20)
    idx = np.where(env > thr)[0]
    return (idx[-1] - idx[0]) / sr if len(idx) else 0.0, (idx[0], idx[-1]) if len(idx) else (0, 0)


def cer(ref, hyp):
    import opencc
    conv = opencc.OpenCC("t2s")
    keep = lambda s: [c for c in conv.convert(s) if c.isalnum()]
    r, h = keep(ref), keep(hyp)
    d = list(range(len(h) + 1))
    for i, rc in enumerate(r, 1):
        prev, d[0] = d[0], i
        for j, hc in enumerate(h, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (rc != hc))
    return d[len(h)] / max(1, len(r))


def pick():
    from mlx_audio.stt.utils import load_model as load_stt
    stt = load_stt(STT)
    rows = []
    for ln in lines():
        slot = ln["b"] - ln["a"]
        best = None
        for name, _ in takes_for(ln):
            p = W / "takes" / f"{ln['scene']}_{ln['id']}_{name}.wav"
            if not p.exists():
                continue
            x, sr = sf.read(p)
            dur, _ = trimmed_len(x, sr)
            hyp = stt.generate(str(p), language="zh").text.strip()
            e = cer(ln["zh"], hyp)
            ratio = dur / slot
            # accuracy first, then how far it has to be stretched (log ratio), small bonus for instruct on shouting
            score = e * 4 + abs(np.log(max(ratio, 1e-3))) - (0.15 if name[0] in "ir" else 0)
            cand = (score, name, round(dur, 2), round(ratio, 2), round(e, 2), hyp)
            print(ln["scene"], ln["id"], name, cand[2:], flush=True)
            if best is None or cand < best:
                best = cand
        rows.append([ln["scene"], ln["id"], best[1], str(best[2]), str(best[3]), str(best[4]), best[5]])
    PICKS.write_text("# scene\tid\ttake\tdur\tratio(dur/slot)\tcer\twhisper\n" + "\n".join("\t".join(r) for r in rows) + "\n")
    print("wrote", PICKS)


def rms(x):
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def mix():
    from scipy.signal import resample_poly
    picks = {(r[0], r[1]): r[2] for r in (l.split("\t") for l in PICKS.read_text().splitlines() if not l.startswith("#"))}
    out = W / "mix"
    out.mkdir(exist_ok=True)
    report = []
    for sc, (t0, length, trim) in SCENES.items():
        sr = 48000
        n = int(length * sr)
        voc, _ = sf.read(W / "sep" / "htdemucs" / f"{sc}_FC" / "vocals.wav")
        voc = voc.mean(1) if voc.ndim > 1 else voc
        dub = np.zeros(n)
        for ln in [l for l in lines() if l["scene"] == sc]:
            p = W / "takes" / f"{sc}_{ln['id']}_{picks[(sc, ln['id'])]}.wav"
            x, xsr = sf.read(p)
            _, (i0, i1) = trimmed_len(x, xsr)
            x = x[max(0, i0 - int(0.03 * xsr)):i1 + int(0.08 * xsr)]
            slot = ln["b"] - ln["a"]
            ratio = (len(x) / xsr) / slot
            tempo = float(np.clip(ratio, 0.8, 1.35)) if ratio > 1.04 or ratio < 0.85 else 1.0
            if tempo != 1.0:
                tmp_in, tmp_out = out / "_in.wav", out / "_out.wav"
                sf.write(tmp_in, x, xsr)
                subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-i", tmp_in, "-af", f"rubberband=tempo={tempo}", tmp_out], check=True)
                x, xsr = sf.read(tmp_out)
            x = resample_poly(x, sr, xsr)
            # level: match the original line's loudness (voiced part of the vocals stem in the slot)
            seg = voc[int(ln["a"] * sr):int(ln["b"] * sr)]
            seg = seg[np.abs(seg) > np.abs(seg).max() * 0.05] if len(seg) else seg
            g = rms(seg) / max(rms(x), 1e-6) if rms(seg) > 0 else 1.0
            x = x * min(g, 8.0) * DUB_GAIN
            s = int(ln["a"] * sr)
            e = min(n, s + len(x))
            dub[s:e] += x[: e - s]
            report.append(f"{sc}\t{ln['id']}\t{ln['spk']}\tslot {slot:.2f}\tratio {ratio:.2f}\ttempo {tempo:.2f}\tover {max(0, len(x)/sr - slot):.2f}s")
        nov, _ = sf.read(W / "sep" / "htdemucs" / f"{sc}_FC" / "no_vocals.wav")
        nov = nov.mean(1) if nov.ndim > 1 else nov
        fc = nov[:n] + dub[: len(nov[:n])]
        sf.write(out / f"{sc}_FC_dub.wav", fc, sr, subtype="PCM_24")
        sf.write(out / f"{sc}_dubvoice.wav", dub, sr, subtype="PCM_24")
        ch = {c: str(W / "scenes" / f"{sc}_{c}.wav") for c in ["FL", "FR", "LFE", "SL", "SR"]}
        ch["FC"] = str(out / f"{sc}_FC_dub.wav")
        order = ["FL", "FR", "FC", "LFE", "SL", "SR"]
        args = [FF, "-nostdin", "-v", "error", "-y"]
        for c in order:
            args += ["-i", ch[c]]
        args += ["-filter_complex", "".join(f"[{i}:a]" for i in range(6)) + "join=inputs=6:channel_layout=5.1(side):map=" +
                 "|".join(f"{i}.0-{c}" for i, c in enumerate(order)) + "[a]", "-map", "[a]", str(out / f"{sc}_dub51.wav")]
        subprocess.run(args, check=True)
        # previews: film video + stereo downmix (dub and original), trimmed
        for tag, audio in [("dub", out / f"{sc}_dub51.wav"), ("orig", W / "scenes" / f"{sc}_51.wav")]:
            subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-ss", str(t0 + trim), "-t", str(length - trim), "-i", str(FILM),
                            "-ss", str(trim), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "libx264", "-crf", "23", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                            "-movflags", "+faststart", str(out / f"pilot_{sc}_{tag}.mp4")], check=True)
        print("rendered", sc, flush=True)
    (ROOT / "work" / "dub" / "fit.tsv").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("gen", "all"):
        gen()
    if step in ("pick", "all"):
        pick()
    if step in ("mix", "all"):
        mix()
