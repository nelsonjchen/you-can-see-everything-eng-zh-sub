"""Find exact on/off times for each zh/onscreen.tsv event: OCR 10 fps frames around its start and end and
look for a keyword. Prints proposed times; with --apply, writes them back (chained cards handled by --apply too).
usage: uv run work/ocr/refine.py [--apply]"""
import json, os, re, shutil, subprocess, sys
FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FILM = "You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv"
OCR = "work/audio/ocr_bin"; TMP = "work/audio/refine"; TSV = "zh/onscreen.tsv"
KEY = {"00:02:04": "EVERYTHING", "00:04:07": "STEVE", "00:04:58": "APPEAL", "00:05:01": "Trial", "00:05:05": "BLOOD",
       "00:05:10": "SENTENCED", "00:05:20": "FRAUD", "00:05:40": "Forget", "00:06:55": "2022", "00:07:02": "centered",
       "00:07:12": "seven", "00:07:20": "May", "00:07:32": "34 days", "00:35:02": "totally", "01:24:21": "Prison",
       "01:25:32": "YEARS", "01:26:14": "staircase", "01:26:21": "Churchill", "01:34:44": "INVENTORS",
       "01:34:55": "INNOCENT", "01:35:34": "INVENTORS", "02:07:28": "Mostly", "02:08:14": "bruise", "02:12:17": "mean",
       "02:14:07": "Palo", "02:17:33": "INNOCENT", "02:50:46": "Billy", "02:50:59": "reporter", "02:51:10": "character",
       **{t: "REMAINING" for t in ["00:27:49", "00:35:27", "00:47:47", "01:07:03", "01:15:45"]}}
def sec(t):
    h, m, r = t.split(":"); s, ms = r.split(","); return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
def fmt(x):
    ms = round(x*1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
def hits(t0, dur, key):
    d = f"{TMP}/w"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    subprocess.run([FF, "-nostdin", "-loglevel", "error", "-ss", f"{t0:.2f}", "-i", FILM, "-t", f"{dur}", "-vf", "fps=10",
                    "-q:v", "3", f"{d}/%05d.jpg"], check=True)
    out = f"{TMP}/w.jsonl"
    if os.path.exists(out): os.remove(out)
    subprocess.run([OCR, d, out], check=True)
    rx = re.compile(re.escape(key), re.I); res = []
    for l in open(out):
        r = json.loads(l)
        if any(rx.search(i["t"]) for i in r["items"]): res.append(t0 + r["s"] / 10)  # s = frame index - 1
    return sorted(res)
lines = open(TSV).read().rstrip("\n").split("\n")
rows = [l.split("\t") for l in lines if not l.startswith("#")]
prop = []
for f in rows:
    a, b = sec(f[0]), sec(f[1]); key = KEY[f[0][:8]]
    hs = hits(a - 2.5, 4.0, key); he = hits(b - 1.5, 4.0, key)
    na = hs[0] if hs else a
    ne = (he[-1] + 0.1) if he else b
    prop.append([na, ne])
    flag = "" if hs and he else "  (keyword not found at " + ("start" if not hs else "end") + ")"
    print(f"{f[0]} {f[1]} -> {fmt(na)} {fmt(ne)}  d=({na-a:+.1f},{ne-b:+.1f}) {key}{flag}")
# Chained cards: a card that builds on the previous one starts when the previous one ends.
for i in range(1, len(rows)):
    if abs(sec(rows[i][0]) - sec(rows[i-1][1])) < 0.01:
        prop[i-1][1] = prop[i][0]
if "--apply" in sys.argv:
    i = 0; out = []
    for l in lines:
        if l.startswith("#"): out.append(l); continue
        f = l.split("\t"); f[0], f[1] = fmt(prop[i][0]), fmt(prop[i][1]); out.append("\t".join(f)); i += 1
    open(TSV, "w").write("\n".join(out) + "\n"); print("applied")
