"""Line width (CJK = 1, half-width = 0.5) and reading speed of the Chinese track."""
import re, sys, collections
sys.path.insert(0, ".")
from subs import parse, load_zh, EN, TS
def width(s): return sum(0.5 if ord(ch) < 0x2E80 and ch != "…" else 1 for ch in s)
def dur(ts):
    g = [int(x) for x in TS.match(ts).groups()]
    a = ((g[0]*60+g[1])*60+g[2])*1000+g[3]; b = ((g[4]*60+g[5])*60+g[6])*1000+g[7]
    return (b - a) / 1000
en, zh = parse(EN), load_zh()
rows = []
for c in en:
    z = zh[c["index"]]
    lines = [l.lstrip("-") for l in z.split("\n")]
    w = max(width(l) for l in lines)
    chars = sum(width(re.sub(r"[，、？！「」『』《》：…\- ]", "", l)) for l in lines)
    rows.append((c["index"], w, chars / max(dur(c["ts"]), 0.3), dur(c["ts"]), z, c["text"].replace("\n", " / ")))
b = collections.Counter(min(int(r[1]) // 2 * 2, 24) for r in rows)
print("max line width histogram:", dict(sorted(b.items())))
print("lines > 16:", sum(r[1] > 16 for r in rows), " > 18:", sum(r[1] > 18 for r in rows), " > 20:", sum(r[1] > 20 for r in rows))
print("cps > 9:", sum(r[2] > 9 for r in rows), " cps > 12:", sum(r[2] > 12 for r in rows))
if len(sys.argv) > 1:
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        for r in rows:
            if r[1] > 16 or r[2] > 9:
                f.write(f"{r[0]}\twidth={r[1]:g}\tcps={r[2]:.1f}\tdur={r[3]:.2f}s\t{r[4]!r}\tEN: {r[5]}\n")
