from app.genres import OTHER, broad_genre, main_artist


def test_broad_genre_folds_detailed_and_junk_genres():
    assert broad_genre('industrial metal') == 'Metal'
    assert broad_genre('Neue Deutsche Härte') == 'Metal'
    assert broad_genre('K-Pop') == 'K-Pop'
    assert broad_genre('electropop') == 'Electronic'
    assert broad_genre('Hip Hop/Rap') == 'Hip-Hop'
    assert broad_genre('Music') == '' and broad_genre('People & Blogs') == '' and broad_genre('') == ''
    assert broad_genre('Parapapa') == ''  # "rap" only as a whole word
    assert OTHER == 'Other'


def test_main_artist_from_file_name_or_tags():
    assert main_artist('Ashes - Naeleck') == 'Naeleck'
    assert main_artist('Влюблён (In love) - Akris & Teddy') == 'Akris & Teddy'
    assert main_artist('Song - Holy Priest feat. Manji') == 'Holy Priest'
    assert main_artist('Hellfire - Holy Priest, Warface & Catalyst') == 'Holy Priest'
    assert main_artist('Song ft. Someone', 'Naeleck - Topic') == 'Naeleck'
    assert main_artist('Solo') == ''
