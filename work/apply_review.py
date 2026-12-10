"""Apply reviewer proposals (index<TAB>text<TAB>reason) to zh/*.tsv."""
import glob, sys
props = {}
for p in sys.argv[1:]:
    for n, line in enumerate(open(p, encoding="utf-8").read().splitlines(), 1):
        if not line.strip(): continue
        parts = line.split("\t")
        if len(parts) < 2 or not parts[0].strip().isdigit():
            print(f"skip {p}:{n}: {line[:60]}"); continue
        props[int(parts[0])] = parts[1].strip()
done = 0
for f in sorted(glob.glob("zh/*.tsv")):
    rows = [l.split("\t", 1) for l in open(f, encoding="utf-8").read().splitlines() if l.strip()]
    out = []
    for i, t in rows:
        if int(i) in props: t = props.pop(int(i)); done += 1
        out.append(f"{i}\t{t}")
    open(f, "w", encoding="utf-8").write("\n".join(out) + "\n")
print(f"applied {done}; unmatched {sorted(props)}")
