"""Render check sheets for zh/onscreen.tsv: per event, frames at start-0.6, start+0.4, middle, end-0.4, end+0.6
with the styled mixed ASS burned in. Rows = events, 4 events per sheet. Output: work/audio/check/sheet_N.jpg"""
import subprocess, sys, os
sys.path.insert(0, ".")
from subs import load_onscreen
FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FILM = "You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv"
ASS = "You.Can.See.Everything.2026.mixed.zh-en.ass"
OUT = "work/audio/check"; os.makedirs(OUT, exist_ok=True)
def sec(t):
    h, m, r = t.strip().split(":"); s, ms = r.split(","); return int(h)*3600+int(m)*60+int(s)+int(ms)/1000
ev = load_onscreen()
only = set(int(x) for x in sys.argv[1:])
rows = []
for n, o in enumerate(ev):
    if only and n not in only: continue
    a, b = (sec(x) for x in o["ts"].split("-->"))
    cells = []
    for k, t in enumerate([a-0.6, a+0.4, (a+b)/2, b-0.4, b+0.6]):
        f = f"{OUT}/e{n:02}_{k}.png"
        subprocess.run([FF, "-nostdin", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-copyts", "-i", FILM,
            "-vf", f"subtitles={ASS},scale=480:-2,drawtext=text='#{n} {int(t//3600)}\\:{int(t%3600//60):02}\\:{t%60:05.2f}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black",
            "-frames:v", "1", f], check=True)
        cells.append(f)
    rows.append(cells)
for i in range(0, len(rows), 4):
    chunk = rows[i:i+4]; files = [c for r in chunk for c in r]
    inputs = sum([["-i", f] for f in files], [])
    layout = "|".join(f"{c*480}_{r*360}" for r in range(len(chunk)) for c in range(5))
    subprocess.run([FF, "-nostdin", "-loglevel", "error", "-y", *inputs, "-filter_complex",
        f"xstack=inputs={len(files)}:layout={layout}", f"{OUT}/sheet_{i//4}.jpg"], check=True)
print("sheets:", (len(rows)+3)//4)
