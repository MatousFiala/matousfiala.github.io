"""Acoustic check of the sibilant minimal pairs -> clean.json + a report.

For the strict contrasts (sz–ś, cz–ć, ż–ź, dż–dź) a voice is allowed for a pair only if,
for that same voice, the soft (alveolo-palatal) word beats the hard (retroflex) word on both:
  - COG: spectral centre of gravity (2–11 kHz) of the hiss, soft higher by >= COG_MIN Hz
  - edge F2: F2 of the vowel next to the consonant, soft higher by >= F2_MIN Hz (palatal transition)
and neither recording is a duration outlier (TTS reading a syllable strangely).
Only voices that recorded both words are considered (the trainer never plays the others,
since the voice would give the answer away). Pairs with no passing voice are left out of
clean.json, so the trainer skips them.

usage: .venv/bin/python check_audio.py      (needs numpy scipy soundfile praat-parselmouth)
"""
import json
import os
from math import gcd

import numpy as np
import parselmouth
import soundfile as sf
from scipy.signal import resample_poly

D = os.path.dirname(os.path.abspath(__file__))
SR = 24000
STRICT = ["sz-si", "cz-ci", "zh-zi", "dzh-dzi"]   # second word of each pair is the soft one
COG_MIN, F2_MIN, DUR_MAX = 300, 100, 1.6


def load(fn):
    x, sr = sf.read(f"{D}/audio/{fn}", always_2d=True)
    x = x.mean(1)
    if sr != SR:
        g = gcd(sr, SR)
        x = resample_poly(x, SR // g, sr // g)
    e = np.abs(x)
    idx = np.where(e > 0.02 * e.max())[0]
    return x[idx[0]:idx[-1] + 1] if len(idx) else x


def frames(x, n=512, hop=240):
    f = np.fft.rfftfreq(n, 1 / SR)
    win = np.hanning(n)
    S = np.array([np.abs(np.fft.rfft(x[i:i + n] * win)) ** 2 for i in range(0, len(x) - n, hop)])
    return f, S, hop, n


def sibilant(x):
    """(COG of the hiss, start time, end time)."""
    f, S, hop, n = frames(x)
    tot = S.sum(1) + 1e-12
    rms = np.sqrt(tot)
    hi = S[:, (f >= 2500) & (f <= 11000)].sum(1) / tot
    ok = rms > 0.05 * rms.max()
    sel = np.where(ok & (hi >= 0.85 * hi[ok].max()))[0]
    band = (f >= 2000) & (f <= 11000)
    spec = S[sel][:, band].mean(0)
    cog = float((spec * f[band]).sum() / spec.sum())
    return cog, (sel[0] * hop + n / 2) / SR, (sel[-1] * hop + n / 2) / SR


def edge_f2(x, t0, t1):
    """Median F2 over 10–35 ms into the vowel after the consonant (or before it, word-finally)."""
    snd = parselmouth.Sound(x, SR)
    pitch = snd.to_pitch(time_step=0.005)
    fm = snd.to_formant_burg(time_step=0.005, max_number_of_formants=5, maximum_formant=5500)
    voiced = [t for t in pitch.xs() if pitch.get_value_at_time(t) == pitch.get_value_at_time(t)]
    after = [t for t in voiced if t > t1 + 0.005]
    if len(after) >= 6:
        a0 = after[0]
        ts = [t for t in after if 0.010 <= t - a0 <= 0.035]
    else:
        before = [t for t in voiced if t < t0 - 0.005]
        if not before:
            return None
        b1 = before[-1]
        ts = [t for t in before if 0.010 <= b1 - t <= 0.035]
    v = [fm.get_value_at_time(2, t) for t in ts]
    v = [a for a in v if a == a]
    return float(np.median(v)) if v else None


def main():
    P = json.load(open(f"{D}/pairs.json", encoding="utf-8"))
    A = json.load(open(f"{D}/audio.json", encoding="utf-8"))
    meas = {}

    def m(f):
        if f["file"] not in meas:
            x = load(f["file"])
            cog, t0, t1 = sibilant(x)
            meas[f["file"]] = dict(cog=cog, f2=edge_f2(x, t0, t1), dur=len(x) / SR)
        return meas[f["file"]]

    clean = {}
    for c in P:
        if c["id"] not in STRICT:
            continue
        print(f"\n=== {c['label']}")
        # typical TTS duration per voice in this contrast, to catch odd readings
        durs = {}
        for p in c["pairs"]:
            for w in p:
                for f in A.get(w[0], []):
                    durs.setdefault(f["speaker"], []).append(m(f)["dur"])
        typical = {s: float(np.median(v)) for s, v in durs.items()}
        out = {}
        for p in c["pairs"]:
            hard, soft = p[0][0], p[1][0]
            H = {f["speaker"]: f for f in A.get(hard, [])}
            S = {f["speaker"]: f for f in A.get(soft, [])}
            passed, notes = [], []
            for spk in sorted(set(H) & set(S)):
                mh, ms = m(H[spk]), m(S[spk])
                dc = ms["cog"] - mh["cog"]
                df = (ms["f2"] - mh["f2"]) if ms["f2"] and mh["f2"] else None
                long_ = max(mh["dur"], ms["dur"]) > DUR_MAX * typical[spk]
                ok = dc >= COG_MIN and df is not None and df >= F2_MIN and not long_
                if ok:
                    passed.append(spk)
                short = spk.replace("pl-PL-", "").replace("Neural", "")
                notes.append(f"{'✓' if ok else '✗'} {short} cog{dc:+.0f} f2{(df if df is not None else float('nan')):+.0f}"
                             + (" LONG" if long_ else ""))
            print(f"  {'KEEP' if passed else 'drop'} {hard}/{soft}: " + "  ".join(notes))
            if passed:
                out[f"{hard}|{soft}"] = passed
        clean[c["id"]] = out
        print(f"  -> {len(out)}/{len(c['pairs'])} pairs kept")
    json.dump(clean, open(f"{D}/clean.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
