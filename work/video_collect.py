"""Collect work/audio/vid/*.json (video_check.py results): total cost, flagged lines -> work/video_flags.tsv."""
import glob, json, sys
sys.path.insert(0, ".")
from subs import parse, load_zh, EN

PRICE = {"gemini-4-carbon": (4.0, 20.0), "gemini-4-hydrogen": (1.5, 7.5)}  # USD per 1M in / out (output includes thinking)
en = {c["index"]: c for c in parse(EN)}
zh = load_zh()
cost, flags, seen, onscreen = 0.0, {}, set(), []
for f in sorted(glob.glob("work/audio/vid/*-*.gemini-4-carbon.json")):
    d = json.load(open(f))
    u = d["usage"]; pin, pout = PRICE[d["model"]]
    cost += u.get("prompt_token_count", 0) * pin / 1e6 + (u.get("candidates_token_count", 0) + u.get("thoughts_token_count", 0)) * pout / 1e6
    onscreen += [(f.split("/")[-1].split(".")[0], t) for t in d.get("onscreen_text", [])]
    for l in d["lines"]:
        seen.add(l["cue"])
        if not l["ok"] and l["cue"] in en:
            flags.setdefault(l["cue"], []).append(l)
with open("work/video_flags.tsv", "w") as o:
    for c in sorted(flags):
        for l in flags[c]:
            o.write(f"{c}\t{en[c]['ts'].split(' -->')[0]}\t{l['confidence']}\t{l['speaker']} -> {l['addressee']}\t"
                    f"EN: {en[c]['text'].replace(chr(10), ' / ')}\tZH: {zh[c].replace(chr(10), ' / ')}\t"
                    f"SUGGEST: {l.get('suggested_zh', '')}\t{l['evidence']}\n")
print(f"lines checked {len(seen)}; flagged {len(flags)}; cost ~${cost:.2f}")
for c, t in onscreen: print("onscreen", c, t)
