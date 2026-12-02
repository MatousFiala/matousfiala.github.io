"""Collect audio for every word in pairs.json -> audio/ + audio.json.

Per word: every native Lingua Libre / Pl-*.ogg recording linked from pl.wiktionary
(several speakers = better ear training), plus edge-tts in both Polish voices.
Re-runnable: skips files already present.  --tts-only skips the (slow, rate-limited) native downloads.
"""
import asyncio
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError

import edge_tts

D = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "polish-minimal-pairs/1.0 (personal ear training)"}
VOICES = ["pl-PL-MarekNeural", "pl-PL-ZofiaNeural"]
# extra takes of Zofia (the only TTS voice with a clean sz/ś, cz/ć hiss), for variety:
# (label suffix, rate, pitch)
VARIANTS = [("slow", "-30%", "+0Hz"), ("low", "+0%", "-20Hz"), ("high-fast", "+15%", "+15Hz")]


def fetch(url, tries=8):
    for attempt in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except HTTPError as e:
            if e.code not in (429, 503) or attempt == tries - 1:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 60 * (attempt + 1)))


def api(host, **params):
    params.update(format="json", formatversion=2)
    return json.loads(fetch(f"https://{host}/w/api.php?" + urllib.parse.urlencode(params)))


def native_files(word):
    """Wiktionary page images that are recordings of exactly this word."""
    try:
        data = api("pl.wiktionary.org", action="parse", page=word, prop="images", redirects=1)
    except HTTPError:
        return []
    if "error" in data:
        return []
    out = []
    for name in data["parse"]["images"]:
        name = name.replace("_", " ")
        stem = name.rsplit(".", 1)[0]
        if (name.startswith("LL-Q809 (pol)-") and stem.endswith("-" + word)) or stem == "Pl-" + word:
            out.append(name)
    return out


def safe(s):
    return re.sub(r"[^\w-]", "_", s)


def main():
    contrasts = json.load(open(f"{D}/pairs.json", encoding="utf-8"))
    words = sorted({w[0] for c in contrasts for p in c["pairs"] for w in p})
    os.makedirs(f"{D}/audio", exist_ok=True)
    path = f"{D}/audio.json"
    meta = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}

    for word in words:
        entry = meta.setdefault(word, [])
        have = {e["file"] for e in entry}
        # TTS, both voices
        for v in VOICES:
            fn = f"{safe(word)}__{v.split('-')[2]}.mp3"
            if fn not in have:
                asyncio.run(edge_tts.Communicate(word, v).save(f"{D}/audio/{fn}"))
                entry.append(dict(file=fn, source="TTS", speaker=v))
        for label, rate, pitch in VARIANTS:
            fn = f"{safe(word)}__Zofia-{label}.mp3"
            if fn not in have:
                asyncio.run(edge_tts.Communicate(word, "pl-PL-ZofiaNeural", rate=rate, pitch=pitch)
                            .save(f"{D}/audio/{fn}"))
                entry.append(dict(file=fn, source="TTS", speaker=f"Zofia ({label})"))
        # native recordings (syllables simply have no page)
        if "--tts-only" not in sys.argv:
            for name in native_files(word):
                speaker = name.split("-")[2] if name.startswith("LL-") else "Pl"
                ext = name.rsplit(".", 1)[1].lower()
                fn = f"{safe(word)}__ll_{safe(speaker)}.{ext}"
                if fn in have:
                    continue
                info = api("commons.wikimedia.org", action="query", prop="imageinfo",
                           iiprop="url", titles="File:" + name)
                pages = info["query"]["pages"]
                if not pages or "imageinfo" not in pages[0]:
                    continue
                open(f"{D}/audio/{fn}", "wb").write(fetch(pages[0]["imageinfo"][0]["url"]))
                entry.append(dict(file=fn, source="Wikimedia Commons (CC BY-SA)", speaker=speaker))
                time.sleep(3)
        print(word, len(entry), [e["speaker"] for e in entry], flush=True)
        json.dump(meta, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
