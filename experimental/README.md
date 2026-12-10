# Experiment: Chinese with its own timing

`You.Can.See.Everything.2026.mixed.zh-en.dual-timing.ass` is the styled mixed track, but the Chinese
is no longer locked to the English cues:

- English shows exactly as in the main track (its own cues, one line where it fits).
- Chinese is re-cut for Chinese reading: when one English sentence is split across cues
  ("He was the president / and chief operating officer of the company"), the Chinese shows the
  whole sentence once (他是總裁，也是公司的營運長) for the full span, instead of changing with each fragment.
  Merges only happen inside a sentence, never across a speaker change or a two-speaker cue,
  and only when the result still fits one 16-character line.
- Very short Chinese subtitles are held up to 1.2 s when there is a gap before the next one.
- Both rows sit at fixed positions (Chinese just above English), so nothing jumps when only one changes.

Result: 3,387 → 3,265 Chinese subtitles (122 merges); Chinese shorter than 1 s: 85 → 17.

What to watch for while testing: whether the English changing underneath a Chinese line that stays put
feels natural or distracting. If it works, the same rules could be tuned to merge more (two-line Chinese).

Rebuild: `uv run work/dual_timing.py` (after `uv run subs.py mux` if the translation changed).
