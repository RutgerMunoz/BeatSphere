"""Music genres: the genre in a song's tags, or its artist's genre looked up on MusicBrainz (a free, open
music database), folded into broad, familiar genres so the Genres list stays short.
"""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from app.lyrics import USER_AGENT, _https

OTHER = 'Other'
# first match wins, so specific names come before the words they contain ("k-pop" before "pop")
_BROAD = [
    ('k-pop', 'K-Pop'), ('j-pop', 'J-Pop'), ('anime', 'Anime'), ('hip hop', 'Hip-Hop'), ('hip-hop', 'Hip-Hop'),
    ('rap', 'Hip-Hop'), ('trap', 'Hip-Hop'), ('drill', 'Hip-Hop'), ('r&b', 'R&B'), ('rnb', 'R&B'), ('soul', 'R&B'),
    ('reggaeton', 'Latin'), ('latin', 'Latin'), ('salsa', 'Latin'), ('bachata', 'Latin'), ('cumbia', 'Latin'),
    ('merengue', 'Latin'), ('banda', 'Latin'), ('metal', 'Metal'), ('neue deutsche', 'Metal'),
    ('industrial', 'Metal'), ('punk', 'Rock'), ('grunge', 'Rock'), ('rock', 'Rock'), ('lo-fi', 'Lo-fi'),
    ('lofi', 'Lo-fi'), ('phonk', 'Electronic'), ('house', 'Electronic'), ('techno', 'Electronic'),
    ('trance', 'Electronic'), ('dubstep', 'Electronic'), ('drum and bass', 'Electronic'), ('edm', 'Electronic'),
    ('electro', 'Electronic'), ('dance', 'Electronic'), ('synth', 'Electronic'), ('reggae', 'Reggae'),
    ('pop', 'Pop'), ('jazz', 'Jazz'), ('blues', 'Blues'), ('classical', 'Classical'), ('orchestra', 'Classical'),
    ('soundtrack', 'Soundtrack'), ('score', 'Soundtrack'), ('video game', 'Soundtrack'), ('country', 'Country'),
    ('folk', 'Folk'), ('gospel', 'Gospel'), ('christian', 'Gospel'), ('ambient', 'Ambient'),
]
GENRES = sorted(dict.fromkeys(name for _, name in _BROAD))  # the choices offered when setting a genre by hand


def broad_genre(text):
    """A broad genre for any genre text ("industrial metal" -> "Metal"); '' for empty or meaningless text."""
    text = (text or '').strip().lower()
    for word, genre in _BROAD:
        if re.search(rf'(?<![a-z]){re.escape(word)}', text):  # word starts: "electropop" counts as electro
            return genre
    return ''


def main_artist(title, tag_artist=''):
    """A song's artist: "Song - Artist" from the file name (BeatSphere's convention), else the tags.

    Duos stay whole ("Rauf & Faik"); featured artists are dropped ("X feat. Y", "X, Y" -> "X").
    """
    name = title.split(' - ', 1)[1] if ' - ' in title else re.sub(r'\s*-\s*topic$', '', tag_artist or '', flags=re.I)
    name = re.sub(r'\[[^\]]*\]|\([^)]*\)', ' ', name)
    return re.split(r'\s+(?:feat\.?|ft\.?|x)\s+|,', name.strip(), flags=re.I)[0].strip()


def _get(url):
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=15, context=_https()) as response:
                return json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as error:
            if error.code != 503 or attempt == 2:  # 503: asked too fast, wait and try again
                raise
            time.sleep(5 * (attempt + 1))


def lookup_artist(artist, song):
    """The artist's broad genre on MusicBrainz, found through one of their songs so artists sharing a name
    aren't mixed up; '' when unknown. Raises OSError when there is no connection.

    Two requests; MusicBrainz allows about one per second, so callers pace their lookups.
    """
    song = ' '.join(re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', song).split()) or song  # "Song (Clip)" -> "Song"
    query = urllib.parse.urlencode({'query': f'recording:"{song}" AND artist:"{artist}"', 'fmt': 'json', 'limit': 1})
    recording = (_get(f'https://musicbrainz.org/ws/2/recording/?{query}').get('recordings') or [{}])[0]
    credit = recording.get('artist-credit') or [{}]
    artist_id = (credit[0].get('artist') or {}).get('id')
    if recording.get('score', 0) < 90 or not artist_id:
        return ''
    time.sleep(1.1)
    found = _get(f'https://musicbrainz.org/ws/2/artist/{artist_id}?inc=genres+tags&fmt=json')
    names = [g.get('name') for g in found.get('genres', [])]  # curated genres first, then the most-voted tags
    names += [t.get('name') for t in sorted(found.get('tags', []), key=lambda t: -t.get('count', 0))]
    for name in names:
        genre = broad_genre(name)
        if genre:
            return genre
    return ''
