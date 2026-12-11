"""Ask a Gemini video model who is speaking to whom, to check gendered/plural pronouns in the Chinese.

usage: video_check.py FIRST LAST [MODEL] [LOCATION]
Cuts the film for cues FIRST..LAST (small 480x360 clip with audio, local only), sends it with the English
and Chinese lines, writes work/audio/vid/<FIRST>-<LAST>.<model>.json with one verdict per line.
"""
import json, os, subprocess, sys
sys.path.insert(0, ".")
from subs import parse, load_zh, EN
from google import genai
from google.genai import types

FILM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "You.Can.See.Everything.2026.REPACK2.720p.AMZN.WEB-DL.DDP5.1.Atmos.H.264-CHORTLE.mkv")
OUT = "work/audio/vid"
first, last = int(sys.argv[1]), int(sys.argv[2])
model = sys.argv[3] if len(sys.argv) > 3 else "gemini-4-carbon"
loc = sys.argv[4] if len(sys.argv) > 4 else "us"


def secs(t):
    h, m, rest = t.strip().split(":"); s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


en = {c["index"]: c for c in parse(EN)}
zh = load_zh()
t0 = secs(en[first]["ts"].split("-->")[0]) - 3
t1 = secs(en[last]["ts"].split("-->")[1]) + 2
os.makedirs(OUT, exist_ok=True)
clip = f"{OUT}/{first}-{last}.mp4"
if not os.path.exists(clip):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(t0), "-t", str(t1 - t0), "-i", FILM,
                    "-vf", "scale=480:360,fps=4", "-c:v", "libx264", "-crf", "30", "-preset", "veryfast",
                    "-ac", "1", "-c:a", "aac", "-b:a", "48k", clip], check=True)

def rel(t): s = secs(t) - t0; return f"{int(s // 60)}:{s % 60:05.2f}"
lines = "\n".join(
    f"[{c}] {rel(en[c]['ts'].split('-->')[0])}-{rel(en[c]['ts'].split('-->')[1])}  EN: {en[c]['text'].replace(chr(10), ' / ')}"
    f"  ZH: {zh[c].replace(chr(10), ' / ')}" for c in range(first, last + 1) if c in en)
bible = open("movie_bible.md").read().split("## Names of things")[0]

prompt = f"""You are checking a Traditional Chinese (Taiwan) subtitle translation of a documentary against the video.
Chinese must choose what English leaves open: 你 (man or unknown) / 妳 (woman) / 你們 (several people) for "you",
他 (man) / 她 (woman) / 他們 / 她們 for third person. Lines starting with "-" in a cue are two speakers, in order.

People in the film:
{bible}

Subtitle lines for this clip (times are relative to the start of the clip):
{lines}

For EVERY line, watch and listen around its time and report: who speaks (name or short description), who they are
addressing, and for each "you"/"he"/"she"/"they" in the line, whom it refers to. Then judge whether the Chinese
pronouns (你/妳/你們/他/她/他們) are right. Only set ok=false when the video gives clear evidence; if you can't
tell (speaker off screen, ambiguous), say so in evidence and keep ok=true with low confidence.
Also note any on-screen text in the clip that is not covered by the subtitles."""

schema = {
    "type": "OBJECT",
    "properties": {
        "lines": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "cue": {"type": "INTEGER"},
            "speaker": {"type": "STRING"},
            "addressee": {"type": "STRING"},
            "refs": {"type": "STRING", "description": "each pronoun in the English line -> who it refers to"},
            "ok": {"type": "BOOLEAN"},
            "suggested_zh": {"type": "STRING", "description": "corrected Chinese if ok is false, else empty"},
            "confidence": {"type": "STRING", "enum": ["high", "medium", "low"]},
            "evidence": {"type": "STRING", "description": "what in the picture/sound shows this"},
        }, "required": ["cue", "speaker", "addressee", "ok", "confidence", "evidence"]}},
        "onscreen_text": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": ["lines"],
}

c = genai.Client(vertexai=True, project="personal-1007", location=loc)
r = c.models.generate_content(
    model=model,
    contents=[types.Part.from_bytes(data=open(clip, "rb").read(), mime_type="video/mp4"), prompt],
    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema))
res = json.loads(r.text)
res["usage"] = r.usage_metadata.model_dump(mode="json", exclude_none=True)
res["model"], res["clip_seconds"] = model, round(t1 - t0, 1)
out = f"{OUT}/{first}-{last}.{model}.json"
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
u = r.usage_metadata
print(f"{out}: {len(res['lines'])} lines, clip {t1 - t0:.0f}s, tokens in {u.prompt_token_count} out {u.candidates_token_count} thought {u.thoughts_token_count}")
for l in res["lines"]:
    if not l["ok"]:
        print(f"  {l['cue']} [{l['confidence']}] {l['speaker']} -> {l['addressee']}: {l.get('suggested_zh', '')}  | {l['evidence']}")
