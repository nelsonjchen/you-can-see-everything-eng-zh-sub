"""Compare the Google STT transcript (work/audio/stt) with the English subtitles; write work/stt_diff.tsv."""
import json, glob, re, sys, difflib
sys.path.insert(0, ".")
from subs import parse, load_zh, EN

PART = 1080.0
SOURCES = [(f, int(re.search(r"part_(\d+)", f).group(1)) * PART) for f in sorted(glob.glob("work/audio/stt/part_*.json"))]
# Re-transcribed holes: work/audio/stt_holes/<start seconds>.json; they replace whatever the long pass had there.
HOLES = [(f, float(re.search(r"([\d.]+)\.json$", f).group(1))) for f in sorted(glob.glob("work/audio/stt_holes/*.json"))]


def load(f, off):
    out = []
    for r in json.load(open(f)).get("results", []):
        for a in r.get("alternatives", [])[:1]:
            for w in a.get("words", []):
                st = float(w.get("startOffset", "0s")[:-1])
                en_ = float(w.get("endOffset", w.get("startOffset", "0s"))[:-1])
                out.append((off + st, off + max(en_, st), w["word"], w.get("speakerLabel", "")))
    return out


hole_spans = []
words = []
for f, off in HOLES:
    ws = load(f, off)
    if ws: hole_spans.append((off, ws[-1][1])); words += ws
for f, off in SOURCES:
    words += [w for w in load(f, off) if not any(a <= w[0] <= b for a, b in hole_spans)]
words.sort()
json.dump(words, open("work/audio/stt_words.json", "w"))

FILLER = set("um uh like you know i mean so oh yeah okay ok well just and but the a an mm hmm mhm".split())
def norm(s):
    s = re.sub(r"\[.*?\]|\(.*?\)|♪", " ", s.lower()).replace("’", "'")
    return [w for w in re.findall(r"[a-z0-9']+", s) if w not in FILLER]

def secs(t):
    h, m, rest = t.strip().split(":"); s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

en, zh = parse(EN), load_zh()
rows = []
for c in en:
    a, b = (secs(x) for x in c["ts"].split("-->"))
    heard = [w for w in words if w[0] >= a - 0.35 and w[1] <= b + 0.35]
    sub, aud = norm(c["text"]), norm(" ".join(w[2] for w in heard))
    if not sub or "♪" in c["text"]: continue
    ratio = difflib.SequenceMatcher(None, sub, aud).ratio()
    missing = [w for w in sub if w not in aud]   # in subtitle, not heard
    extra = [w for w in aud if w not in sub]     # heard, not in subtitle
    spk = sorted({w[3] for w in heard})
    rows.append((c["index"], ratio, missing, extra, c["text"].replace("\n", " "), " ".join(w[2] for w in heard), zh[c["index"]], spk))

flag = [r for r in rows if r[1] < 0.5 and len(r[2]) >= 2]
with open("work/stt_diff.tsv", "w") as f:
    for r in flag:
        f.write(f"{r[0]}\t{r[1]:.2f}\tSUB: {r[4]}\tHEARD: {r[5]}\tZH: {r[6].replace(chr(10), " / ")}\tspk={','.join(r[7])}\n")
print(f"words {len(words)}; cues compared {len(rows)}; mean match {sum(r[1] for r in rows)/len(rows):.2f}; "
      f"exact-ish (>=0.8) {sum(r[1]>=0.8 for r in rows)}; flagged {len(flag)}")
