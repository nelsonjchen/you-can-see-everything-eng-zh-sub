# You Can See Everything (2026): English + Chinese subtitles

**Status: finished and mothballed (December 2026).** The subtitle files in this folder are final.
The film itself isn't in the repo and the local MKVs were deleted. To pick this up again, put the source MKV
(named under "Source") back in this folder; `./mux_mkv.sh`, the OCR scripts and the dub pilot all need it.
Editing lines in `zh/` and running `uv run subs.py mux` works without it.

`work/dub/` holds the script and tools for a three-scene Mandarin dub experiment (CosyVoice 3 on MLX). Its audio,
voice samples and Python environments were local only and are gone; `work/dub/dub.py` shows how they were used.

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

## Audio check (Google Speech-to-Text)

The English subtitles were checked against the film's audio with Google Chirp 3 (`work/stt_compare.py`,
result in `work/stt_diff.tsv`). Chirp 3 batch accepts at most 20 minutes per file and 5 files per request,
and silently skipped long stretches inside 18-minute pieces; those were redone as clips of 3 minutes or less.
Final coverage: all but 20 of 3,236 spoken cues. Mean match 0.85; the remaining differences are overlapping
speech, recognition errors or normal subtitle trimming. Only cue 3357 changed ("I got faster").
Audio and transcripts stay local in `work/audio/` (ignored).

A second pass used Gemini Transcribe 1 (`work/gemini_compare.py`, result in `work/gemini_diff.tsv`,
which marks whether Chirp agrees). It ran as twelve 15-minute clips with 10 s overlap (diarization
only works under 15 minutes), plus a 2-minute window re-run around each of the 11 cuts so no word is
judged without context, plus one re-run where it silently skipped 117.8-119.5 min. Cost was well
under $1 at pay-as-you-go (batch is not offered for this model). Gemini drops short interjections
("Yeah", "Mm") and its word times sometimes lag a cue, so on its own it matched the subtitles slightly
less well than Chirp (0.83 vs 0.85); the two agree with each other at 0.90. Where both disagreed with
the subtitle, cue 2535 looked wrong (both heard "I can't"), but the video check below showed the
subtitle was right, so no line changed from the Gemini audio pass.

## Video check (Gemini 4 Carbon)

Chinese has to pick 你/妳/你們 and 他/她/牠 where English doesn't. `work/video_check.py` sends a scene
(480x360, audio included) with its English and Chinese lines to Gemini 4 Carbon and asks who speaks to whom
for every line. Only the busy scenes went through: stretches where Gemini Transcribe heard 3+ voices and the
lines carry a gendered pronoun or two speakers (24 scenes, 42 chunks, 2,100 lines, about 86 of 174 minutes).
Cost about $9.40, almost twice the $5 estimate because of thinking tokens. Gemini 4 Hydrogen was tried on a test
scene and made a confident wrong call, so it wasn't used.
`work/video_collect.py` gathers the 23 flagged lines into `work/video_flags.tsv`; all were checked against
frames. 19 were applied (see the bible), including one of my own earlier frame checks (2990) that was wrong.

Experimental: `experimental/` holds a mixed track where the Chinese has its own timing (see its README).

## Source

Subtitle tracks extracted from
`You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv`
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

## Codex review (GPT-6.3-Astra)

A second-opinion review of every Chinese cue by OpenAI Codex (`gpt-6.3-astra`, high reasoning, read-only
sandbox), 13 chunks of about 250 cues, about a minute each. `work/codex/run.sh FIRST LAST` runs one chunk.
It raised 152 flags; 131 were applied after checking against the English, mostly fixing English word
order carried across cue pairs. See the bible's "Codex review" section.

## Muxed MKV

The source MKV now lives in the project folder (gitignored). `./mux_mkv.sh` (after `uv run subs.py mux`)
writes `You.Can.See.Everything.2026.720p.zh-Hant.en.mkv` with the original video, audio and subtitles plus
three of ours: 繁體中文（台灣） (default), 中英雙語 styled ASS, and 中英雙語 SRT. No video re-encode, a few seconds.
The ASS uses PingFang TC and Helvetica Neue (macOS system fonts, not attached).

## On-screen text

`zh/onscreen.tsv` holds translated on-screen text (title card, headlines, opening and closing cards, countdown
cards, a text message, the prison sign) as `start<TAB>end<TAB>zh<TAB>English`. `subs.py mux` puts these at the
top of the frame in every Chinese track. Times come from Apple Vision OCR: compile `work/ocr/ocr.swift`, extract
1 fps frames with ffmpeg into `work/audio/frames/`, and run `ocr DIR OUT.jsonl`; it can resume.
`work/ocr/refine.py` re-OCRs 10 fps windows around each event's start and end to tighten its times (`--apply`
writes them back; check chained boundaries by hand). `work/ocr/check_sheets.py [index...]` renders contact
sheets (5 frames per event, mixed ASS burned in) into `work/audio/check/` for a visual pass.
A fifth column `raise` marks events with film text at the bottom (news chyrons, the NYT headline, countdown
cards): during them the styled ASS tracks lift dialogue (MarginV 300) so it doesn't sit on that text.
The SRT tracks can't do this per cue and stay at the bottom.
