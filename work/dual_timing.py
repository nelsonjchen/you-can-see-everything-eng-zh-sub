"""EXPERIMENT: mixed ASS where Chinese has its own timing.

English keeps the original cues. Chinese re-cuts them for Chinese reading:
consecutive fragments of one sentence (the English does not end with . ? ! before the next cue; gap < 0.6 s, no two-speaker cue, combined line <= 16 chars,
span <= 6 s) become one Chinese subtitle, and short Chinese subtitles are held longer (min 1.2 s)
when the gap to the next one allows. Positions are fixed (Chinese just above English) so nothing jumps.
"""
import re, sys
sys.path.insert(0, ".")
from subs import parse, load_zh, EN, TS, width, compact, ass_time, ass_text, ASS_EN_MAX, ASS_HEADER, load_onscreen, sign_ass, raised_spans, is_raised, RAISED_MARGIN

OUT = "experimental/You.Can.See.Everything.2026.mixed.zh-en.dual-timing.ass"
GAP, SPAN, MIN_DUR, ZH_MAX = 0.6, 6.0, 1.2, 16


def secs(t):
    h, m, rest = t.strip().split(":"); s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def fmt(x):
    cs = round(x * 100); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def join(a, b):
    if a.endswith("…") and b.startswith("…"): return a[:-1] + "…" + b[1:]
    if re.search(r"[？！…」』》]$", a): return a + b
    return a + "，" + b


en, zh = parse(EN), load_zh()
cues = []
for c in en:
    a, b = (secs(x) for x in c["ts"].split("-->"))
    cues.append({"a": a, "b": b, "zh": zh[c["index"]], "en": c["text"],
                 "open": not re.search(r"[.?!\"']$|--$|\.\.\.$|♪$", c["text"].strip())})

groups = []
for c in cues:
    dash = c["zh"].startswith("-")
    g = groups[-1] if groups else None
    if (g and g["open"] and not dash and not g["dash"] and "\n" not in c["zh"] and "\n" not in g["zh"]
            and c["a"] - g["b"] < GAP and c["b"] - g["a"] <= SPAN
            and width(join(g["zh"], c["zh"])) <= ZH_MAX):
        g["zh"], g["b"], g["n"], g["open"] = join(g["zh"], c["zh"]), c["b"], g["n"] + 1, c["open"]
    else:
        groups.append({"a": c["a"], "b": c["b"], "zh": c["zh"], "dash": dash, "n": 1, "open": c["open"]})

for g, nxt in zip(groups, groups[1:] + [None]):
    if g["b"] - g["a"] < MIN_DUR:
        limit = nxt["a"] - 0.08 if nxt else g["a"] + MIN_DUR
        g["b"] = max(g["b"], min(g["a"] + MIN_DUR, limit))

spans = raised_spans()
lift = lambda a, b: RAISED_MARGIN - 48 if is_raised(a * 1000, b * 1000, spans) else 0
# Fixed positions on a 1440x1080 canvas: English hangs down from y=962, Chinese sits on y=956.
head = ASS_HEADER.replace("[Script Info]", "[Script Info]\nTitle: EXPERIMENT dual timing")
ev = []
for g in groups:
    zl = compact(g["zh"].split("\n"), ZH_MAX, width, " ")
    ev.append(f"Dialogue: 1,{fmt(g['a'])},{fmt(g['b'])},ZH,,0,0,0,,{{\\an2\\pos(720,{956 - lift(g['a'], g['b'])})}}{ass_text(zl)}")
for c in cues:
    el = compact(c["en"].split("\n"), ASS_EN_MAX, len, " ")
    ev.append(f"Dialogue: 0,{fmt(c['a'])},{fmt(c['b'])},EN,,0,0,0,,{{\\an8\\pos(720,{962 - lift(c['a'], c['b'])})}}{ass_text(el)}")
for o in load_onscreen():
    a, b = (secs(x) for x in o["ts"].split("-->"))
    ev.append(f"Dialogue: 0,{fmt(a)},{fmt(b)},SIGN,,0,0,0,,{sign_ass(o['zh'])}")
open(OUT, "w", encoding="utf-8-sig").write(head + "\n".join(ev) + "\n")


def cps(items):
    n = 0
    for x in items:
        chars = width(re.sub(r"[，、？！「」『』《》：…\- \n]", "", x["zh"]))
        n += chars / max(x["b"] - x["a"], 0.3) > 9
    return n


print(f"Chinese subtitles: {len(cues)} -> {len(groups)} "
      f"({sum(g['n'] > 1 for g in groups)} merged); over 9 chars/s: {cps(cues)} -> {cps(groups)}; "
      f"shorter than 1 s: {sum(c['b'] - c['a'] < 1 for c in cues)} -> {sum(g['b'] - g['a'] < 1 for g in groups)}")
print("wrote", OUT)
