# Which speaker is each cue? CAM++ embeddings (from CosyVoice) vs the reference clips.
import sys, numpy as np, soundfile as sf
sys.path.insert(0, "../../..")
from subs import parse, EN
from mlx_audio.tts.utils import load_model
import mlx.core as mx
from scipy.signal import resample_poly
m = load_model("mlx-community/Fun-CosyVoice3-0.5B-2512-fp16")
m._ensure_model_loaded(); m._ensure_tokenizers_loaded()
enc = m._speaker_encoder
def emb(x):
    e = np.array(enc(mx.array(x.astype(np.float32)), sample_rate=16000)).reshape(-1)
    return e / np.linalg.norm(e)
def load16(p, a=None, b=None):
    x, sr = sf.read(p)
    if x.ndim > 1: x = x.mean(1)
    if a is not None: x = x[int(a*sr):int(b*sr)]
    return resample_poly(x, 16000, sr)
refs = {n: emb(load16(f"refs/{n}.wav")) for n in ["liz","nathan","nathan2","joe","billy","billy_angry","amanda"]}
def ms(t): h,mi,r=t.strip().split(":"); s,x=r.split(","); return int(h)*3600+int(mi)*60+int(s)+int(x)/1000
SC = {"s1":(693,708,2025.0), "s2":(1758,1786,5427.0), "s3":(2700,2732,7797.0)}
cs = {c["index"]: c for c in parse(EN)}
for s,(a,b,off) in SC.items():
    for i in range(a,b+1):
        st,en = (ms(x)-off for x in cs[i]["ts"].split("-->"))
        x = load16(f"sep/htdemucs/{s}_FC/vocals.wav", st, en)
        if len(x) < 16000*0.5: print(s,i,"short"); continue
        e = emb(x); sc = sorted(((float(e@v),n) for n,v in refs.items()), reverse=True)
        print(s, i, f"{st:5.1f}-{en:5.1f}", " ".join(f"{n}:{v:.2f}" for v,n in sc[:3]), "|", cs[i]["text"].replace("\n"," / ")[:50])
