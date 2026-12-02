# Polish minimal pairs trainer

    python3 server.py            # http://localhost:8770/
    python3 server.py --lan      # also reachable from a phone on the same Wi-Fi (http://<pc-ip>:8770/)

- `pairs.json`: the contrasts and their word pairs, each word as `[word, gloss, IPA]`. Left button = first item of each pair.
- `stats.json`: one answer log per contrast, `"TFTT..."` (T = correct). Delete it to reset.
- `build_audio.py`: fills `audio/` + `audio.json`. Each word gets every native Lingua Libre recording
  from pl.wiktionary (CC BY-SA, Wikimedia Commons) plus two edge-tts voices and three extra Zofia takes (slow / low / high-fast); one is picked at random
  each trial. Re-run after editing `pairs.json` (needs `edge_tts`: `../deck/.venv/bin/python build_audio.py`).

Keys: `J` left · `K` right · `Space` replay · `Enter` next · `L` other word (after answering) · `Esc` back.
After answering, `J`/`K` play each word so you can compare.
Sibilant contrasts (sz–ś, cz–ć, ż–ź, dż–dź) are vetted acoustically: `.venv/bin/python check_audio.py`
writes `clean.json`, which lists, per pair, the voices whose recordings really make the difference
(hiss centre of gravity + palatal vowel transition). The trainer only plays those, and in every contrast only
voices that recorded both words of a pair. Re-run it after changing pairs or audio. Marek (TTS) fails these
on every pair; the multilingual edge-tts voices were tested and rejected (they misread Polish sibilants).
Port 8765 is AnkiConnect's, so this uses 8770.
