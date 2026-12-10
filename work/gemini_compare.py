"""Second audio check with Gemini Transcribe 1 (work/audio/gem); three-way compare with the subtitles and Chirp 3.

Clips: work/audio/gem/NN.json = film audio from NN*900 s, 910 s long (10 s overlap).
Seams: work/audio/gem/seam_NN.json = 120 s window from NN*900+5-60, re-transcribed so every
cut point has a minute of context on both sides; its middle 60 s replaces the clip words there.
Writes work/gemini_diff.tsv: cues where Gemini disagrees with the subtitle, marked whether Chirp agrees.
"""
import json, glob, re, sys, difflib
sys.path.insert(0, ".")
from subs import parse, load_zh, EN

G = "work/audio/gem"
CLIP, OVER = 900.0, 10.0


def sec(s): return float(s.rstrip("s")) if s else None


def load(f, off, tag):
    d = json.load(open(f))
    out = []
    for p in d["candidates"][0]["content"].get("parts", []):
        a = p.get("audio_transcription") or {}
        for w in a.get("words", []):
            st = sec(w.get("start_offset")) or 0.0
            en_ = sec(w.get("end_offset")) or st
            out.append((off + st, off + max(en_, st), w["word"], f"{tag}:{a.get('speaker_label', '')}"))
    return out


words = []
for f in sorted(glob.glob(f"{G}/[0-9][0-9].json")):
    i = int(f[-7:-5]); off = i * CLIP
    lo = off + (OVER / 2 if i else 0)          # each clip owns [start+5, start+905): the overlap is split down the middle
    hi = off + CLIP + OVER / 2
    words += [w for w in load(f, off, f"c{i}") if lo <= w[0] < hi]
missing_clips = [i for i in range(12) if not glob.glob(f"{G}/{i:02d}.json")]

for f in sorted(glob.glob(f"{G}/seam_*.json")):
    i = int(f[-7:-5]); off = i * CLIP + OVER / 2 - 60
    keep = (off + 30, off + 90)                 # middle minute around the cut, heard with 60 s context each side
    seam = [w for w in load(f, off, f"s{i}") if keep[0] <= w[0] < keep[1]]
    words = [w for w in words if not keep[0] <= w[0] < keep[1]] + seam
# Holes: work/audio/gem/hole_<start>.json, a short window re-run where the clip pass silently skipped speech.
for f in sorted(glob.glob(f"{G}/hole_*.json")):
    off = float(re.search(r"hole_([\d.]+)\.json$", f).group(1))
    hole = load(f, off, f"h{int(off)}")
    if hole:
        span = (hole[0][0], hole[-1][1])
        words = [w for w in words if not span[0] <= w[0] <= span[1]] + hole
words.sort()
json.dump(words, open(f"{G}/words.json", "w"))
chirp = [tuple(w) for w in json.load(open("work/audio/stt_words.json"))]

FILLER = set("um uh like you know i mean so oh yeah okay ok well just and but the a an mm hmm mhm".split())
def norm(s):
    s = re.sub(r"\[.*?\]|\(.*?\)|♪", " ", s.lower()).replace("’", "'")
    return [w for w in re.findall(r"[a-z0-9']+", s) if w not in FILLER]

def secs(t):
    h, m, rest = t.strip().split(":"); s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

def heard(ws, a, b): return [w for w in ws if w[0] >= a - 0.35 and w[1] <= b + 0.35]
def ratio(x, y): return difflib.SequenceMatcher(None, x, y).ratio()

en, zh = parse(EN), load_zh()
rows, unheard = [], 0
for c in en:
    a, b = (secs(x) for x in c["ts"].split("-->"))
    sub = norm(c["text"])
    if not sub or "♪" in c["text"]: continue
    g, ch = heard(words, a, b), heard(chirp, a, b)
    gn, cn = norm(" ".join(w[2] for w in g)), norm(" ".join(w[2] for w in ch))
    if not gn: unheard += 1
    rows.append(dict(i=c["index"], g=ratio(sub, gn), c=ratio(sub, cn), gc=ratio(gn, cn),
                     sub=c["text"].replace("\n", " "), gt=" ".join(w[2] for w in g), ct=" ".join(w[2] for w in ch),
                     zh=zh[c["index"]].replace("\n", " / "), miss=[w for w in sub if w not in gn]))

# Flag where Gemini disagrees with the subtitle. "both" = Chirp also disagrees (strong signal); "gem-only" = only Gemini does.
flag = [r for r in rows if r["g"] < 0.5 and len(r["miss"]) >= 2 and r["gt"]]
with open("work/gemini_diff.tsv", "w") as f:
    for r in flag:
        tag = "both" if r["c"] < 0.5 else "gem-only"
        f.write(f"{r['i']}\t{tag}\tg={r['g']:.2f} c={r['c']:.2f}\tSUB: {r['sub']}\tGEMINI: {r['gt']}\tCHIRP: {r['ct']}\tZH: {r['zh']}\n")
n = len(rows)
print(f"gemini words {len(words)} (missing clips: {missing_clips or 'none'}); cues {n}; unheard by gemini {unheard}")
print(f"mean match sub~gemini {sum(r['g'] for r in rows)/n:.3f}  sub~chirp {sum(r['c'] for r in rows)/n:.3f}  gemini~chirp {sum(r['gc'] for r in rows)/n:.3f}")
print(f"flagged {len(flag)}: both {sum(r['c'] < 0.5 for r in flag)}, gemini-only {sum(r['c'] >= 0.5 for r in flag)}")
