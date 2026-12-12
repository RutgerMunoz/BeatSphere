from app.lyrics import current_line, parse_lrc, song_and_artist


def test_parse_lrc_orders_timed_lines_and_skips_info_tags():
    text = '[ar:Queen]\n[00:12.50]Is this the real life?\n[00:05.00][01:05.00]Chorus\n'
    assert parse_lrc(text) == [(5.0, 'Chorus'), (12.5, 'Is this the real life?'), (65.0, 'Chorus')]


def test_parse_lrc_keeps_plain_lyrics_untimed():
    assert parse_lrc('\nFirst line\n\nSecond line') == [(None, 'First line'), (None, ''), (None, 'Second line')]


def test_current_line_follows_the_song():
    lines = [(5.0, 'a'), (12.5, 'b'), (65.0, 'c')]
    assert [current_line(lines, t) for t in (0, 5, 30, 70)] == [-1, 0, 1, 2]
    assert current_line([(None, 'plain')], 30) == -1


def test_song_and_artist_from_file_names_and_tags():
    assert song_and_artist('Ashes - Naeleck') == ('Ashes', 'Naeleck')
    assert song_and_artist('Du hast (Official Video) [4K]', 'Rammstein') == ('Du hast', 'Rammstein')
    assert song_and_artist('Solo Song') == ('Solo Song', '')
