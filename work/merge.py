"""Fix drift in a zh/*.tsv file: merge line N into line N-1, then renumber.

  uv run work/merge.py zh/1787.tsv 1852 1940 1967
Each number is a line (as currently numbered) to fold into the line before it.
"""
import sys

path, folds = sys.argv[1], {int(x) for x in sys.argv[2:]}
rows = [l.split("\t", 1) for l in open(path, encoding="utf-8").read().splitlines() if l.strip()]
first = int(rows[0][0])
out = []
for idx, text in rows:
    if int(idx) in folds:
        out[-1] = out[-1] + text
    else:
        out.append(text)
with open(path, "w", encoding="utf-8") as f:
    for i, t in enumerate(out):
        f.write(f"{first + i}\t{t}\n")
print(f"{path}: {len(rows)} -> {len(out)} lines, last cue {first + len(out) - 1}")
