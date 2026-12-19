import numpy as np, soundfile as sf, sys
x, sr = sf.read("sep/htdemucs/s3_FC/vocals.wav"); x = x.mean(1) if x.ndim > 1 else x
def f0s(a, b, hop=0.02, win=0.04):
    out = []
    for t in np.arange(a, b - win, hop):
        f = x[int(t*sr):int((t+win)*sr)]
        if np.sqrt((f**2).mean()) < 0.01: continue
        f = f - f.mean(); c = np.correlate(f, f, "full")[len(f)-1:]
        lo, hi = int(sr/400), int(sr/70); k = lo + np.argmax(c[lo:hi])
        if c[k] > 0.4*c[0]: out.append((round(t,2), int(sr/k)))
    return out
for a, b, lab in [(1.3,2.5,"2700"),(2.5,4.0,"2701"),(4.0,5.6,"2702"),(11.0,12.2,"2705"),(17.3,18.3,"2708"),(20.7,21.8,"2710"),
                  (33.2,34.5,"2718"),(38.1,39.4,"2721"),(47.1,48.8,"2727"),(55.5,57.8,"2731")]:
    v = f0s(a, b); hz = [h for _, h in v]
    print(lab, "frames", len(hz), "median", int(np.median(hz)) if hz else "-", " ".join(f"{t}:{h}" for t, h in v[::3]))
