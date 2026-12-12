"""Song lyrics: reading timed (LRC) or plain lyrics, and finding them online on LRCLIB (lrclib.net).

LRCLIB is a free, open lyrics library; many songs come with timings so the line being sung can light up.
"""

import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

LRCLIB = 'https://lrclib.net/api'
USER_AGENT = 'BeatSphere (https://github.com/RutgerMunoz/BeatSphere)'  # LRCLIB asks apps to name themselves
_STAMP = re.compile(r'\[(\d+):(\d+(?:\.\d+)?)\]')
_NOISE = re.compile(r'\[[^\]]*\]|\((?:[^)]*(?:official|video|lyric|audio|visuali[sz]er|music|hd|4k)[^)]*)\)', re.I)


def parse_lrc(text):
    """Lyrics as [(seconds or None, line)]: timed lines in time order, or every line untimed for plain lyrics."""
    timed, plain = [], []
    for raw in (text or '').splitlines():
        stamps = _STAMP.findall(raw)
        line = _STAMP.sub('', raw).strip()
        if stamps:
            timed += [(int(m) * 60 + float(s), line) for m, s in stamps]
        elif not re.fullmatch(r'\[[a-z]+:.*\]', raw.strip(), re.I):  # skip [ar:...] style info tags
            plain.append((None, line))
    if timed:
        return sorted(timed, key=lambda item: item[0])
    while plain and not plain[0][1]:
        plain.pop(0)
    return plain


def current_line(lines, position):
    """Index of the timed line being sung at `position` seconds; -1 before the first line or for plain lyrics."""
    index = -1
    for i, (seconds, _) in enumerate(lines):
        if seconds is None or seconds > position:
            break
        index = i
    return index


def song_and_artist(title, artist=''):
    """Song and artist to search for: tag artist when known, else the "Song - Artist" file-name convention."""
    clean = ' '.join(_NOISE.sub(' ', title).split())
    if not artist and ' - ' in clean:
        clean, artist = (part.strip() for part in clean.split(' - ', 1))
    return clean, ' '.join(_NOISE.sub(' ', artist or '').split())


def _https():
    """Android's Python can't see the phone's certificates, so use the bundled certifi list when present."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _get(url):
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request, timeout=12, context=_https()) as response:
        return json.loads(response.read().decode('utf-8'))


def _text(record):
    return (record or {}).get('syncedLyrics') or (record or {}).get('plainLyrics') or ''


def download(title, artist='', duration=0):
    """Lyrics text from LRCLIB ('' when none is found). Raises OSError when there is no connection.

    Tries the "Song - Artist" from the file name and the artist in the tags (YouTube's "X - Topic" cleaned up).
    """
    song, name_artist = song_and_artist(title)
    tag_artist = re.sub(r'\s*-\s*topic$', '', song_and_artist('', artist)[1], flags=re.I)
    artists = [a for a in dict.fromkeys((name_artist, tag_artist)) if a]
    for who in artists:
        query = {'track_name': song, 'artist_name': who}
        if duration:
            query['duration'] = int(round(duration))
        try:
            found = _text(_get(f'{LRCLIB}/get?{urllib.parse.urlencode(query)}'))
            if found:
                return found
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
    for words in dict.fromkeys(f'{song} {who}'.strip() for who in artists or ['']):
        results = _get(f'{LRCLIB}/search?{urllib.parse.urlencode({"q": words})}')
        for record in results if isinstance(results, list) else []:
            if _text(record):
                return _text(record)
    return ''
