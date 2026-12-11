#!/bin/bash
# Mux our subtitle tracks into a copy of the film. Run after `uv run subs.py mux`.
# The source MKV and the output are gitignored.
set -e
cd "$(dirname "$0")"
SRC=You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv
OUT=You.Can.See.Everything.2026.720p.zh-Hant.en.mkv
mkvmerge -q -o "$OUT" \
  --title "You Can See Everything (2026) 袒裎相見" \
  --default-track-flag 2:0 --default-track-flag 3:0 --default-track-flag 4:0 "$SRC" \
  --language 0:zh-Hant-TW --track-name "0:繁體中文（台灣）" --default-track-flag 0:1 \
    You.Can.See.Everything.2026.zh-Hant.srt \
  --language 0:zh-Hant-TW --track-name "0:中英雙語 (styled)" --default-track-flag 0:0 \
    You.Can.See.Everything.2026.mixed.zh-en.ass \
  --language 0:zh-Hant-TW --track-name "0:中英雙語 (SRT)" --default-track-flag 0:0 \
    You.Can.See.Everything.2026.mixed.zh-en.srt \
  --track-order 0:0,0:1,1:0,2:0,3:0,0:2,0:3,0:4
echo "wrote $OUT"
mkvmerge -J "$OUT" | python3 -c 'import json,sys;[print(t["id"],t["type"],t["properties"].get("language_ietf"),t["properties"].get("track_name"),t["properties"].get("default_track")) for t in json.load(sys.stdin)["tracks"]]'
