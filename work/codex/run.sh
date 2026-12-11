#!/bin/bash
# usage: run.sh FIRST LAST
cd "$(dirname "$0")/../.."
F=$1; L=$2
sed "s/{FIRST}/$F/; s/{LAST}/$L/" work/codex/brief.md > work/codex/p_$F.md
codex exec -m gpt-6.3-astra -c model_reasoning_effort=high -s read-only --skip-git-repo-check \
  -o work/codex/out_$F.tsv - < work/codex/p_$F.md > work/codex/log_$F.txt 2>&1
echo "done $F $? $(wc -l < work/codex/out_$F.tsv 2>/dev/null)"
