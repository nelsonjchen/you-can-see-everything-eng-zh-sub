"""Flag cues whose Chinese probably belongs to a neighbouring cue."""
import sys
sys.path.insert(0, ".")
from subs import parse, load_zh, EN
en, zh = parse(EN), load_zh()
for c in en:
    i, e, z = c["index"], c["text"].replace("\n", " "), zh[c["index"]]
    dash_e = c["text"].startswith("-")
    dash_z = z.startswith("-")
    words = len(e.split())
    flags = []
    if dash_e != dash_z: flags.append("dash")
    if words <= 2 and len(z) > 14: flags.append("short-en/long-zh")
    if words >= 9 and len(z) < 5: flags.append("long-en/short-zh")
    if flags: print(f"{i:>4} {','.join(flags):<18} {e[:50]:<50} | {z[:40]}")
