"""One-time pass applying Netflix Traditional Chinese punctuation rules to zh/*.tsv."""
import glob, re
for f in sorted(glob.glob("zh/*.tsv")):
    out = []
    for line in open(f, encoding="utf-8").read().splitlines():
        idx, t = line.split("\t", 1)
        t = t.replace("·", "")                      # no middle dot in names
        t = t.replace("──", "…").replace("……", "…") # interruptions and pauses: one U+2026
        t = re.sub(r"…+", "…", t)
        parts = t.split("\\n")
        fixed = []
        for p in parts:
            p = p.strip()
            p = re.sub(r"。(?=.)", "，", p)          # no periods: mid-line period becomes comma
            p = re.sub(r"，(?=[」』])", "", p)
            p = re.sub(r"[，。、]+$", "", p)          # nothing at end of line
            p = re.sub(r"[，。、]+(?=[」』]$)", "", p)
            p = re.sub(r"，…", "…", p)
            fixed.append(p)
        out.append(f"{idx}\t{'\\n'.join(fixed)}")
    open(f, "w", encoding="utf-8").write("\n".join(out) + "\n")
