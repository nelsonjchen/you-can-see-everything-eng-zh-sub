"""Build, check and mux the English + Chinese subtitle track.

  uv run subs.py build     # work/cues.txt: one line per English cue, with SDH hints
  uv run subs.py check     # every English cue has exactly one non-empty Chinese line
  uv run subs.py mux       # write the Chinese-only and the mixed SRT

Chinese translations live in zh/*.tsv as `index<TAB>text`; a literal `\\n`
in the text is a line break. English timing is the source of truth.

On-screen text (title card, captions, texts, posts) lives in zh/onscreen.tsv as
`start<TAB>end<TAB>zh text<TAB>English original`, times as HH:MM:SS,mmm; a line
starting with ~ is a small gloss line. It goes on
top of the frame ({\\an8} in SRT, the SIGN style in ASS) in the Chinese and mixed tracks.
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
ASS_OUT = ROOT / "You.Can.See.Everything.2026.mixed.zh-en.ass"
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
    for f in sorted(glob.glob(str(ROOT / "zh" / "[0-9]*.tsv"))):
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
ASS_EN_MAX = 58  # styled track: English is smaller, so a longer line still fits the 4:3 frame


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


# Styled mixed track: large white Chinese, smaller pale-grey English, both with an outline and soft shadow.
ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1440
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ZH,PingFang TC,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,3,1.5,2,60,60,48,1
Style: EN,Helvetica Neue,44,&H00D8D8D8,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2.4,1.2,2,60,60,48,1
Style: SIGN,PingFang TC,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,3,1.5,8,60,60,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ass_time(t):
    h, m, rest = t.strip().split(":")
    sec, ms = rest.split(",")
    return f"{int(h)}:{m}:{sec}.{int(ms) // 10:02d}"


def ass_text(lines):
    return r"\N".join(l.replace("{", "(").replace("}", ")").replace("\\", "/") for l in lines)


def ass_event(ts, zh_lines, en_lines, margin=0):
    start, end = (ass_time(x) for x in ts.split("-->"))
    zh, en = r"{\rZH}" + ass_text(zh_lines), r"{\rEN}" + ass_text(en_lines)
    text = rf"{zh}\N{en}" if ZH_FIRST else rf"{en}\N{zh}"
    return f"Dialogue: 0,{start},{end},ZH,,0,0,{margin},,{text}"


ONSCREEN = ROOT / "zh" / "onscreen.tsv"


def load_onscreen():
    """On-screen text events: [{ts, start, zh}] (start in ms, for sorting)."""
    if not ONSCREEN.exists():
        return []
    out = []
    for n, line in enumerate(ONSCREEN.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        a, b, z = line.split("\t")[:3]
        m = TS.match(f"{a} --> {b}")
        if not m:
            raise SystemExit(f"{ONSCREEN.name}:{n}: bad times {a!r} {b!r}")
        g = [int(x) for x in m.groups()]
        f = line.split("\t")
        out.append({"ts": f"{a} --> {b}", "start": ((g[0] * 60 + g[1]) * 60 + g[2]) * 1000 + g[3],
                    "end": ((g[4] * 60 + g[5]) * 60 + g[6]) * 1000 + g[7],
                    "zh": z.replace("\\n", "\n").strip(), "raise": len(f) > 4 and f[4].strip() == "raise"})
    return out


def sign_srt(zh):
    """On-screen text for SRT: a line starting with ~ is a small gloss line; SRT cannot size it."""
    return r"{\an8}" + "\n".join(l.lstrip("~") for l in zh.split("\n"))


def sign_ass(zh):
    """On-screen text for ASS: ~ lines are drawn smaller."""
    return r"\N".join((r"{\fs40}" + ass_text([l[1:]]) + r"{\fs}") if l.startswith("~") else ass_text([l])
                      for l in zh.split("\n"))


RAISED_MARGIN = 300  # ASS MarginV for dialogue lifted above burned-in text at the bottom (1080 canvas)


def raised_spans():
    """(start_ms, end_ms) spans where dialogue should sit higher in the styled tracks."""
    return [(o["start"], o["end"]) for o in load_onscreen() if o["raise"]]


def is_raised(start_ms, end_ms, spans):
    return any(start_ms < b and end_ms > a for a, b in spans)


def ms(t):
    h, m, rest = t.strip().split(":"); s, x = rest.split(",")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(x)


def numbered(items):
    """items: (start_ms, ts, text) -> SRT blocks sorted by time and renumbered."""
    return [f"{i}\n{ts}\n{text}\n" for i, (_, ts, text) in enumerate(sorted(items, key=lambda x: x[0]), 1)]


def mux():
    if not check():
        raise SystemExit("not muxing: fix the problems above")
    en, zh = parse(EN), load_zh()
    zh_blocks, mix_blocks, ass_events = [], [], []
    spans = raised_spans()
    for c in en:
        z = zh[c["index"]]
        zh_blocks.append((c["start"], c["ts"], z))
        # Mixed track: keep it to as few lines as possible (ideally one Chinese + one English).
        zl = compact(z.split("\n"), ZH_MAX, width, " ")
        el = c["text"].split("\n")
        el_ass = compact(el, ASS_EN_MAX, len, " ")
        el = compact(el, EN_MAX, len, " ")
        z, e = "\n".join(zl), "\n".join(el)
        both = f"{z}\n{e}" if ZH_FIRST else f"{e}\n{z}"
        mix_blocks.append((c["start"], c["ts"], both))
        a, b = (ms(x) for x in c["ts"].split("-->"))
        ass_events.append(ass_event(c["ts"], zl, el_ass, RAISED_MARGIN if is_raised(a, b, spans) else 0))
    for o in load_onscreen():
        top = sign_srt(o["zh"])
        zh_blocks.append((o["start"], o["ts"], top))
        mix_blocks.append((o["start"], o["ts"], top))
        start, end = (ass_time(x) for x in o["ts"].split("-->"))
        ass_events.append(f"Dialogue: 0,{start},{end},SIGN,,0,0,0,,{sign_ass(o['zh'])}")
    ZH_OUT.write_text("\n".join(numbered(zh_blocks)), encoding="utf-8")
    MIX_OUT.write_text("\n".join(numbered(mix_blocks)), encoding="utf-8")
    ASS_OUT.write_text(ASS_HEADER + "\n".join(ass_events) + "\n", encoding="utf-8-sig")
    print(f"wrote {ZH_OUT.name}, {MIX_OUT.name} and {ASS_OUT.name}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    {"build": build, "check": check, "mux": mux, "pair": pair}[cmd](*sys.argv[2:])
