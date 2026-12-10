"""Build, check and mux the English + Chinese subtitle track.

  uv run subs.py build     # work/cues.txt: one line per English cue, with SDH hints
  uv run subs.py check     # every English cue has exactly one non-empty Chinese line
  uv run subs.py mux       # write the Chinese-only and the mixed SRT

Chinese translations live in zh/*.tsv as `index<TAB>text`; a literal `\\n`
in the text is a line break. English timing is the source of truth.
"""

import glob
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
STEM = "You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE"
EN = ROOT / f"{STEM}.en.srt"
SDH = ROOT / f"{STEM}.en.sdh.srt"
ZH_OUT = ROOT / "You.Can.See.Everything.2026.zh-Hant.srt"
MIX_OUT = ROOT / "You.Can.See.Everything.2026.mixed.zh-en.srt"
ZH_FIRST = True

TS = re.compile(r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)")
CJK = re.compile(r"[㐀-鿿]")


def parse(path):
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.split("\n")
        m = TS.match(lines[1]) if len(lines) > 1 else None
        if not m:
            raise SystemExit(f"{path.name}: bad block {block[:60]!r}")
        g = [int(x) for x in m.groups()]
        start = ((g[0] * 60 + g[1]) * 60 + g[2]) * 1000 + g[3]
        cues.append({"index": int(lines[0]), "ts": lines[1].strip(),
                     "start": start, "text": "\n".join(lines[2:])})
    return cues


def load_zh():
    zh = {}
    for f in sorted(glob.glob(str(ROOT / "zh" / "*.tsv"))):
        for n, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            idx, _, txt = line.partition("\t")
            idx = int(idx)
            if idx in zh:
                raise SystemExit(f"{f}:{n}: cue {idx} translated twice")
            zh[idx] = txt.replace("\\n", "\n").strip()
    return zh


def build():
    en, sdh = parse(EN), parse(SDH)
    by_start = {}
    for c in sdh:
        by_start.setdefault(c["start"], []).append(c["text"])
    out = []
    for c in en:
        hint = ""
        sd = by_start.get(c["start"], [])
        flat = lambda s: " / ".join(s.split("\n"))
        if sd and flat(sd[0]) != flat(c["text"]):
            hint = f"  {{SDH: {flat(sd[0])}}}"
        out.append(f"{c['index']} [{c['ts'][:8]}] {flat(c['text'])}{hint}")
    Path(ROOT / "work").mkdir(exist_ok=True)
    (ROOT / "work" / "cues.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{len(en)} cues -> work/cues.txt")


def check():
    en, zh = parse(EN), load_zh()
    idx = [c["index"] for c in en]
    missing = [i for i in idx if i not in zh]
    extra = sorted(set(zh) - set(idx))
    empty = [i for i in idx if i in zh and not zh[i]]
    no_cjk = [i for i in idx if zh.get(i) and not CJK.search(zh[i])]
    print(f"{len(zh)}/{len(idx)} translated; missing {len(missing)}, extra {len(extra)}, empty {len(empty)}")
    for name, lst in [("missing", missing), ("extra", extra), ("empty", empty)]:
        if lst:
            print(f"  {name}: {lst[:40]}{' ...' if len(lst) > 40 else ''}")
    if no_cjk:
        print(f"  no Chinese characters (check these are intentional): {no_cjk}")
    return not (missing or extra or empty)


def pair(start, end):
    """Print English and Chinese side by side, to catch cues that drifted."""
    en, zh = parse(EN), load_zh()
    for c in en:
        if int(start) <= c["index"] <= int(end):
            e = c["text"].replace("\n", " ")
            print(f"{c['index']:>4} {e[:48]:<48} | {zh.get(c['index'], '<missing>')}")


ZH_MAX = 16  # Netflix Traditional Chinese: characters per line
EN_MAX = 42  # Netflix English: characters per line


def width(s):
    """Chinese line width: full-width characters count 1, half-width 0.5."""
    return sum(0.5 if ord(ch) < 0x2E80 and ch != "…" else 1 for ch in s)


def compact(lines, limit, measure, sep):
    """For the mixed track: put a cue's lines on one line when that still fits.

    Two speakers ("-A" / "-B") are joined with a space so the cue keeps both dashes."""
    if len(lines) < 2:
        return lines
    joined = sep.join(l.strip() for l in lines)
    return [joined] if measure(joined) <= limit else lines


def mux():
    if not check():
        raise SystemExit("not muxing: fix the problems above")
    en, zh = parse(EN), load_zh()
    zh_blocks, mix_blocks = [], []
    for c in en:
        z = zh[c["index"]]
        zh_blocks.append(f"{c['index']}\n{c['ts']}\n{z}\n")
        # Mixed track: keep it to as few lines as possible (ideally one Chinese + one English).
        zl = compact(z.split("\n"), ZH_MAX, width, " ")
        el = c["text"].split("\n")
        dash = el[0].startswith("-") and len(el) == 2
        el = compact(el, EN_MAX, len, " ") if dash or len(el) == 2 else el
        z, e = "\n".join(zl), "\n".join(el)
        both = f"{z}\n{e}" if ZH_FIRST else f"{e}\n{z}"
        mix_blocks.append(f"{c['index']}\n{c['ts']}\n{both}\n")
    ZH_OUT.write_text("\n".join(zh_blocks), encoding="utf-8")
    MIX_OUT.write_text("\n".join(mix_blocks), encoding="utf-8")
    print(f"wrote {ZH_OUT.name} and {MIX_OUT.name}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    {"build": build, "check": check, "mux": mux, "pair": pair}[cmd](*sys.argv[2:])
