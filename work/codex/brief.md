You are reviewing Traditional Chinese (Taiwan) subtitles for the film "You Can See Everything" (2026). Read-only: do not edit any file.

Inputs in the current directory:
- movie_bible.md: characters, names, pronoun rules (你/妳/你們/牠), conventions and past decisions. Read it first and follow it; do not re-flag things it records as decided.
- The English SRT (cue N in the SRT = cue N in the zh files): You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.en.srt
- zh/*.tsv: "cue<TAB>zh text", \n inside text = line break.

Review ONLY cues {FIRST}-{LAST}, reading a few cues either side for context.
Judge as a native Taiwan subtitle editor (Netflix zh-Hant style: max 16 chars/line, 2 lines, no sentence-final 。，, 「」 quotes, Taiwan vocabulary not mainland). Flag only real problems:
- mistranslation or lost meaning, jokes/wordplay that fall flat, wrong register or tone (swearing softened, too stiff)
- wrong pronoun gender/number per the bible, wrong name form
- mainland usage (e.g. 视频→影片 style issues, 質量 for quality, 信息, 搞定 overuse) or unnatural Chinese
- style-guide violations
A quotation running across several cues opens with 「 on every cue (Netflix convention); do not flag that. Do not flag matters of taste where the current line is fine. Be sparing: precision beats recall.

Output ONLY TSV lines, no header, no prose:
cue<TAB>severity(high|med|low)<TAB>category<TAB>problem in English (short)<TAB>suggested zh (use \n for line break)
If nothing is wrong in the range, output nothing.
