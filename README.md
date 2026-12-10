# You Can See Everything (2026): English + Chinese subtitles

Goal: a mixed English + Chinese subtitle track for *You Can See Everything* (2026).

## Output

- `You.Can.See.Everything.2026.mixed.zh-en.srt`: Chinese line on top, English below, on the English track's timing.
- `You.Can.See.Everything.2026.zh-Hant.srt`: Chinese only, same timing.
- `You.Can.See.Everything.2026.mixed.zh-en.ass`: the mixed track styled (recommended where the player supports ASS,
  e.g. mpv, IINA, VLC): large white Chinese over smaller grey English, laid out for the 4:3 frame.
  3345 of 3387 cues are exactly one Chinese line over one English line.

The Chinese is Traditional Chinese with Taiwan usage. Claude translated it by hand from the English track
(no machine-translation API), after reading the whole film and writing `movie_bible.md`
(names, recurring terms, the "Who's on First" wordplay, the "it" vs "something" argument, scene outline).
Two Fable reviewers then checked every cue for Taiwan usage, meaning, pronouns and profanity strength
(`work/review_A.tsv`, `work/review_B.tsv`, one reason per change).

On-screen fit follows Netflix's Traditional Chinese style guide: at most 16 characters per Chinese line,
9 characters per second, no periods, `…` for interruptions. Long lines were condensed rather than wrapped,
so 92% of cues are one Chinese line. The mixed track also joins a cue's English onto one line when it fits
in 42 characters (and dash dialogue onto one line per language when it fits), so most cues are one Chinese line
over one English line: 2723 cues use 2 lines, 645 use 3, 19 two-speaker cues use 4.

## Source

Subtitle tracks extracted from
`~/Torrents/You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv`
(no Chinese track in this release):

```bash
mkvextract tracks <file>.mkv 2:<file>.en.srt 3:<file>.en.sdh.srt 4:<file>.es-419.srt
```

- `*.en.srt`: English (lead track: cue numbers and timing)
- `*.en.sdh.srt`: English SDH (used only for speaker hints)
- `*.es-419.srt`: Spanish (Latin America), unused

## Layout and commands

- `zh/*.tsv`: the translation, one line per English cue: `index<TAB>Chinese` (`\n` = line break).
- `subs.py`:
  - `uv run subs.py build`: writes `work/cues.txt`, the English cues with SDH speaker hints (reading aid).
  - `uv run subs.py check`: every English cue has exactly one non-empty Chinese line.
  - `uv run subs.py pair 900 950`: English and Chinese side by side for a range.
  - `uv run subs.py mux`: writes the two SRTs and the ASS. Set `ZH_FIRST = False` for English on top.
- `work/measure.py`: line width and reading-speed report (`work/measure.py out.txt` lists over-limit cues).
- `work/style.py`, `work/apply_review.py`: the punctuation pass and the review-apply script used once.
- `work/drift.py`: flags cues whose Chinese likely belongs to a neighbouring cue (dash-dialogue mismatch, length outliers).
- `work/merge.py`: folds a split line back into the previous one and renumbers a `zh/*.tsv` file.

To fix a line: edit it in `zh/`, then run `uv run subs.py mux`.

Prior art: `~/code/no-other-choice-kor-2-eng-zh-sub-cobble` (Gemini translate + mux),
`~/code/zh-en-mixed-exit8` (merge an existing Chinese SRT onto English timing).

Preview the styled track on a frame (Homebrew `ffmpeg` lacks libass; `ffmpeg-full` has it):

```bash
/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg -ss 134 -copyts -i <file>.mkv -vf subtitles=You.Can.See.Everything.2026.mixed.zh-en.ass -frames:v 1 preview.jpg
```
