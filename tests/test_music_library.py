from pathlib import Path

from app.music_library import scan_music_files, supported_extensions


def test_supported_extensions_include_common_audio_types():
    assert '.mp3' in supported_extensions
    assert '.wav' in supported_extensions
    assert '.ogg' in supported_extensions
    assert '.m4a' in supported_extensions


def test_scan_music_files_filters_to_audio_ext_and_sorts_results(tmp_path):
    music_dir = tmp_path / 'music'
    music_dir.mkdir()

    valid_a = music_dir / 'track_one.mp3'
    valid_b = music_dir / 'track_two.wav'
    invalid = music_dir / 'notes.txt'
    valid_a.write_text('audio')
    valid_b.write_text('audio')
    invalid.write_text('not audio')

    tracks = scan_music_files([music_dir])

    assert [track.path for track in tracks] == [str(valid_a), str(valid_b)]
    assert tracks[0].title == 'track_one'
    assert tracks[1].title == 'track_two'


def test_scan_keeps_the_file_name_exactly(tmp_path):
    name = 'Bohemian Rhapsody (Live) - Queen $ & [Remix] 100%'
    (tmp_path / f'{name}.mp3').write_text('audio')
    assert scan_music_files([tmp_path])[0].title == name


def _id3_frame(frame_id, body):
    import struct

    return frame_id.encode() + struct.pack('>I', len(body)) + b'\x00\x00' + body


def test_metadata_and_cover_from_id3_tags(tmp_path):
    from app.music_library import extract_cover, read_metadata

    frames = (_id3_frame('TPE1', b'\x03Queen') + _id3_frame('TALB', b'\x03A Night at the Opera')
              + _id3_frame('APIC', b'\x00image/png\x00\x03\x00' + b'\x89PNG fake'))
    size = len(frames)
    synchsafe = bytes([(size >> 21) & 127, (size >> 14) & 127, (size >> 7) & 127, size & 127])
    song = tmp_path / 'song.mp3'
    song.write_bytes(b'ID3\x03\x00\x00' + synchsafe + frames + b'\x00' * 64)

    meta = read_metadata(str(song))
    assert (meta['artist'], meta['album']) == ('Queen', 'A Night at the Opera')
    cover = extract_cover(str(song), tmp_path / 'covers')
    assert cover.endswith('.png') and Path(cover).read_bytes() == b'\x89PNG fake'


def test_metadata_is_blank_for_untagged_files(tmp_path):
    from app.music_library import extract_cover, read_metadata

    song = tmp_path / 'plain.mp3'
    song.write_bytes(b'not really audio')
    assert read_metadata(str(song)) == {'artist': '', 'album': '', 'genre': '', 'duration': 0.0}
    assert extract_cover(str(song), tmp_path) is None


def test_tracks_from_index_filters_types_dedupes_and_sorts():
    from app.music_library import tracks_from_index

    paths = ['/m/Zebra.mp3', '/w/voice-note.opus', '/d/notes.txt', '/m/Zebra.mp3', '/m/apple_pie.FLAC']
    assert [t.title for t in tracks_from_index(paths)] == ['apple_pie', 'voice-note', 'Zebra']


def test_album_art_lookup_survives_unlistable_folder(tmp_path, monkeypatch):
    from pathlib import Path

    from app.favorite_playlist_ui import FavoritePlaylistScreen

    song = tmp_path / 'song.mp3'
    song.write_bytes(b'')

    def refuse(self):
        raise PermissionError('listing blocked')

    monkeypatch.setattr(Path, 'iterdir', refuse)
    assert FavoritePlaylistScreen.resolve_album_art(str(song)) is None


def _image(width, height, paint):
    """RGBA bytes, rows from the top; paint(x, y) returns the pixel."""
    return b''.join(bytes(paint(x, y)) for y in range(height) for x in range(width))


def test_artwork_box_trims_see_through_padding_only():
    from app.music_library import artwork_box

    def thumbnail(x, y):  # 100x100: see-through top/bottom 20px, flat brown bars 20px left/right, art inside
        if y < 20 or y >= 80:
            return 0, 0, 0, 0
        if x < 20 or x >= 80:
            return 90, 60, 20, 255
        return (x * 7) % 256, (y * 13) % 256, (x * y) % 256, 255

    x, y, w, h = artwork_box(_image(100, 100, thumbnail), 100, 100, 4)
    assert (x, y, w, h) == (0, 20, 100, 60)
    side = min(w, h)  # the centred square crop then lands exactly on the art
    assert (x + (w - side) // 2, y + (h - side) // 2, side) == (20, 20, 60)


def test_artwork_box_keeps_solid_and_off_centre_pictures():
    from app.music_library import artwork_box

    plain = _image(50, 50, lambda x, y: (200, 30, 40, 255))  # a one-colour cover is kept whole
    assert artwork_box(plain, 50, 50, 4) == (0, 0, 50, 50)
    corner = _image(60, 40, lambda x, y: (255, 0, 0, 255) if x < 30 and y < 20 else (0, 0, 0, 0))
    assert artwork_box(corner, 60, 40, 4) == (0, 0, 30, 20)
    assert artwork_box(bytes(30), 10, 1, 3) == (0, 0, 10, 1)  # no alpha: nothing to trim


def test_read_lyrics_and_genre_from_tags(tmp_path):
    from app.music_library import read_lyrics, read_metadata

    frames = (_id3_frame('TCON', b'\x03Rock')
              + _id3_frame('USLT', b'\x03eng\x00' + b'[00:01.00]Hello lyric line'))
    size = len(frames)
    synchsafe = bytes([(size >> 21) & 127, (size >> 14) & 127, (size >> 7) & 127, size & 127])
    song = tmp_path / 'song.mp3'
    song.write_bytes(b'ID3\x03\x00\x00' + synchsafe + frames + b'\x00' * 64)
    assert read_metadata(str(song))['genre'] == 'Rock'
    assert read_lyrics(str(song)) == '[00:01.00]Hello lyric line'
