"""The song summary bar at the bottom and the full-screen Now Playing view it opens."""

from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget

from app.library_views import fmt_time
from app.ui.widgets import (AlbumArt, Card, EqualizerBars, Pressable, ThemedLabel, animate, app, cover_fill,
                            gradient_texture)


class MiniPlayer(Card):
    """Bottom summary of the playing song; tap or swipe up to open Now Playing."""

    def __init__(self, **kwargs):
        super().__init__(orientation='horizontal', size_hint_y=None, height=0, opacity=0,
                         padding=[dp(8), dp(8), dp(10), dp(8)], spacing=dp(8), radius=dp(20), **kwargs)
        with self.canvas.after:
            self._bar_color = Color()
            self._bar = RoundedRectangle(radius=[dp(2)])
        self.progress = 0
        # Fixed square, vertically centered: sizing it from the bar's height drew it low and clipped while the
        # bar was still animating open.
        self.art = AlbumArt(size_hint=(None, None), size=(dp(50), dp(50)), pos_hint={'center_y': 0.5})
        texts = BoxLayout(orientation='vertical', padding=[0, dp(2)])
        self.title = ThemedLabel(text='', bold=True, font_size='15sp', shorten=True, translate=False)
        self.subtitle = ThemedLabel(text='', role='muted', font_size='12sp', shorten=True, translate=False)
        texts.add_widget(self.title)
        texts.add_widget(self.subtitle)
        self.eq = EqualizerBars(size_hint=(None, None), size=(dp(20), dp(16)), pos_hint={'center_y': 0.5})
        # Fixed square sizes keep these perfectly round instead of stretching to the bar's height.
        self.prev_btn = Pressable(text='◀◀', icon=True, font_size='14sp', size_hint=(None, None), size=(dp(40), dp(40)),
                                  radius=dp(20), bg_role='surface', pos_hint={'center_y': 0.5})
        self.play_btn = Pressable(text='▶', icon=True, font_size='20sp', size_hint=(None, None), size=(dp(50), dp(50)),
                                  radius=dp(25), selected=True, pos_hint={'center_y': 0.5})
        self.next_btn = Pressable(text='▶▶', icon=True, font_size='14sp', size_hint=(None, None), size=(dp(40), dp(40)),
                                  radius=dp(20), bg_role='surface', pos_hint={'center_y': 0.5})
        for widget in (self.art, texts, self.eq, self.prev_btn, self.play_btn, self.next_btn):
            self.add_widget(widget)
        self.prev_btn.bind(on_release=lambda *_: app().previous_track())
        self.play_btn.bind(on_release=lambda *_: app().toggle_play())
        self.next_btn.bind(on_release=lambda *_: app().next_track())
        self.bind(pos=self._redraw_bar, size=self._redraw_bar)
        app().bind(palette=lambda *_: self._redraw_bar())

    def show(self):
        if self.height == 0:
            animate(self, 0.4, 'out_back', height=dp(72), opacity=1)

    def set_progress(self, fraction):
        self.progress = fraction
        self._redraw_bar()

    def _redraw_bar(self, *_):
        self._bar_color.rgba = app().palette['primary']
        inset = dp(18)
        self._bar.pos = (self.x + inset, self.y + dp(3))
        self._bar.size = (max((self.width - inset * 2) * self.progress, 0), dp(3))

    def on_touch_down(self, touch):
        if self.height and self.collide_point(*touch.pos):
            if super().on_touch_down(touch):  # a button took it
                return True
            touch.ud['mini_start'] = touch.y
            return True
        return False

    def on_touch_up(self, touch):
        if 'mini_start' in touch.ud and (self.collide_point(*touch.pos) or touch.y - touch.ud['mini_start'] > dp(30)):
            app().open_now_playing()
            return True
        return super().on_touch_up(touch)


class NowPlayingView(FloatLayout):
    """Full-screen player that slides up over the app; swipe down or tap ▾ to close."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.is_open = False
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = Rectangle()
            self._tint = Color(0, 0, 0, 0)
            self._tint_rect = Rectangle()
            self._cover_color = Color(1, 1, 1, 0)  # "Full background" cover style
            self._cover = Rectangle()
            self._fade = Rectangle()  # cover fades into the background behind the controls
            self._scrim = Rectangle()  # darker top so the buttons stay readable
        self._cover_path = ''
        col = BoxLayout(orientation='vertical', padding=[dp(22), dp(14), dp(22), dp(26)], spacing=dp(10),
                        pos_hint={'x': 0, 'y': 0})  # follows the view as it slides; FloatLayout leaves unhinted children behind

        top = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        close = Pressable(text='▾', icon=True, font_size='24sp', size_hint_x=None, width=dp(48), radius=dp(24),
                          bg_role='surface')
        close.bind(on_release=lambda *_: self.close())
        self.source_label = ThemedLabel(text='NOW PLAYING', role='muted', font_size='12sp', bold=True, halign='center')
        self.fav_btn = Pressable(text='♡', icon=True, font_size='22sp', size_hint_x=None, width=dp(48), radius=dp(24),
                                 bg_role='surface')
        self.fav_btn.bind(on_release=lambda *_: app().toggle_current_favorite())
        cover_btn = Pressable(text='✎', icon=True, font_size='20sp', size_hint_x=None, width=dp(48), radius=dp(24),
                              bg_role='surface')
        cover_btn.bind(on_release=lambda *_: app().pick_song_cover())
        lyrics_btn = Pressable(text='♪', icon=True, font_size='22sp', size_hint_x=None, width=dp(48), radius=dp(24),
                               bg_role='surface')
        lyrics_btn.bind(on_release=lambda *_: app().show_lyrics())
        # spin mode: shuffle and repeat move up here (the spin replaces ◀◀ ▶▶)
        self.spin_shuffle = Pressable(text='⇄', icon=True, font_size='18sp', size_hint_x=None, width=dp(48),
                                      radius=dp(24), bg_role='surface')
        self.spin_repeat = Pressable(text='↻', icon=True, font_size='20sp', size_hint_x=None, width=dp(48),
                                     radius=dp(24), bg_role='surface')
        self.spin_shuffle.bind(on_release=lambda *_: app().toggle_shuffle())
        self.spin_repeat.bind(on_release=lambda *_: app().cycle_repeat())
        for widget in (close, self.spin_shuffle, self.spin_repeat, self.source_label, lyrics_btn, cover_btn,
                       self.fav_btn):
            top.add_widget(widget)
        col.add_widget(top)

        self.art = AlbumArt(big=True)
        col.add_widget(self.art)

        self.title = ThemedLabel(text='', bold=True, font_size='24sp', size_hint_y=None, height=dp(36),
                                 halign='center', shorten=True, translate=False)
        self.artist = ThemedLabel(text='', role='muted', font_size='15sp', size_hint_y=None, height=dp(24),
                                  halign='center', shorten=True, translate=False)
        col.add_widget(self.title)
        col.add_widget(self.artist)

        self.slider = Slider(min=0, max=1, value=0, size_hint_y=None, height=dp(34), value_track=True,
                             value_track_width=dp(4), cursor_size=(dp(18), dp(18)), background_width=dp(30))
        self._dragging = False
        self.slider.bind(on_touch_down=self._drag_start, on_touch_up=self._seek)
        timeline = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(52))
        timeline.add_widget(self.slider)
        times = BoxLayout(size_hint_y=None, height=dp(18))
        self.elapsed = ThemedLabel(text='0:00', role='muted', font_size='12sp')
        self.total = ThemedLabel(text='0:00', role='muted', font_size='12sp', halign='right')
        times.add_widget(self.elapsed)
        times.add_widget(self.total)
        timeline.add_widget(times)
        timeline_row = BoxLayout(size_hint_y=None, height=dp(72), spacing=dp(14))
        timeline_row.add_widget(timeline)
        self.spin_play = Pressable(text='▶', icon=True, font_size='26sp', radius=dp(36), gradient=True,
                                   size_hint=(None, None), size=(dp(72), dp(72)))  # spin mode: play beside the timeline
        self.spin_play.bind(on_release=lambda *_: app().toggle_play())
        timeline_row.add_widget(self.spin_play)
        col.add_widget(timeline_row)

        self.controls = controls = BoxLayout(size_hint_y=None, height=dp(84), spacing=dp(10), padding=[0, dp(6)])
        self.shuffle_btn = Pressable(text='⇄', icon=True, font_size='20sp', radius=dp(24), bg_role='surface')
        prev_btn = Pressable(text='◀◀', icon=True, font_size='20sp', radius=dp(26), bg_role='surface')
        self.play_btn = Pressable(text='▶', icon=True, font_size='30sp', radius=dp(36), gradient=True,
                                  size_hint_x=1.5)
        next_btn = Pressable(text='▶▶', icon=True, font_size='20sp', radius=dp(26), bg_role='surface')
        self.repeat_btn = Pressable(text='↻', icon=True, font_size='22sp', radius=dp(24), bg_role='surface')
        self.shuffle_btn.bind(on_release=lambda *_: app().toggle_shuffle())
        prev_btn.bind(on_release=lambda *_: app().previous_track())
        self.play_btn.bind(on_release=lambda *_: app().toggle_play())
        next_btn.bind(on_release=lambda *_: app().next_track())
        self.repeat_btn.bind(on_release=lambda *_: app().cycle_repeat())
        for widget in (self.shuffle_btn, prev_btn, self.play_btn, next_btn, self.repeat_btn):
            controls.add_widget(widget)
        col.add_widget(controls)
        col.add_widget(Widget(size_hint_y=None, height=dp(8)))
        self.add_widget(col)

        self.bind(pos=self._redraw, size=self._redraw)
        app().bind(palette=self._redraw, spin_skip=self._layout_for_spin, cover_style=self._redraw)
        self._layout_for_spin()

    def _layout_for_spin(self, *_):
        """Spin mode: no ◀◀ ▶▶ row; shuffle and repeat in the top bar, play beside the timeline."""
        spin = app().spin_skip
        for widget, width in ((self.spin_shuffle, dp(48)), (self.spin_repeat, dp(48)), (self.spin_play, dp(72))):
            widget.width, widget.opacity, widget.disabled = (width if spin else 0), int(spin), not spin
        self.controls.height, self.controls.opacity, self.controls.disabled = (0 if spin else dp(84)), int(not spin), spin
        self.source_label.opacity = int(not spin)

    def _redraw(self, *_):
        palette = app().palette
        self._bg.texture = gradient_texture(palette['bg'], palette['bg2'])
        self._bg.pos, self._bg.size = self.pos, self.size
        self._tint.rgba = list(palette['primary'][:3]) + [0.06]
        self._tint_rect.pos, self._tint_rect.size = self.pos, self.size
        full = app().cover_style == 'full' and self.width and self.height
        texture = cover_fill(self._cover_path or 'assets/icon.png', self.width / self.height) if full else None
        self._cover_color.a = 1 if texture is not None else 0
        self._cover.texture = texture
        self._cover.pos, self._cover.size = self.pos, self.size
        fade_h = self.height * 0.62
        self._fade.texture = gradient_texture(list(palette['bg'][:3]) + [1], list(palette['bg'][:3]) + [0])
        self._fade.pos, self._fade.size = self.pos, (self.width, fade_h)
        self._scrim.texture = gradient_texture((0, 0, 0, 0), (0, 0, 0, 0.45))
        self._scrim.pos, self._scrim.size = (self.x, self.top - self.height * 0.22), (self.width, self.height * 0.22)

    def open(self):
        self.is_open = True
        self.y = -self.height
        self.opacity = 1
        animate(self, 0.42, 'out_cubic', y=0)

    def close(self):
        self.is_open = False
        animate(self, 0.32, 'in_cubic', y=-self.height - dp(10))

    def update(self, title, artist, cover, playing, position, length, favorite, shuffle, repeat):
        self.title.text = title
        self.artist.text = artist
        self.art.source = cover
        if cover != self._cover_path:
            self._cover_path = cover
            self._redraw()
        self.art.spinning = playing
        self.play_btn.text = self.spin_play.text = '❚❚' if playing else '▶'
        self.fav_btn.text = '♥' if favorite else '♡'
        self.fav_btn.fg_role = 'primary' if favorite else 'text'
        for shuffle_btn, repeat_btn in ((self.shuffle_btn, self.repeat_btn), (self.spin_shuffle, self.spin_repeat)):
            shuffle_btn.selected = shuffle
            repeat_btn.selected = repeat != 'off'
            repeat_btn.text = '↻1' if repeat == 'one' else '↻'
        self.set_position(position, length)

    def set_position(self, position, length):
        if not self._dragging:  # don't yank the knob out from under the user's finger
            self.slider.value = position / length if length else 0
        self.elapsed.text = fmt_time(position)
        self.total.text = fmt_time(length)

    def _drag_start(self, slider, touch):
        self._dragging = slider.collide_point(*touch.pos)

    def _seek(self, slider, touch):
        if self._dragging:
            self._dragging = False
            app().seek_fraction(slider.value)

    def on_touch_down(self, touch):
        if not self.is_open or not self.collide_point(*touch.pos):
            return False
        touch.ud['np_start'] = touch.y
        super().on_touch_down(touch)
        return True  # the view is opaque: nothing underneath gets the touch

    def on_touch_up(self, touch):
        if not self.is_open:
            return False
        if touch.ud.get('np_start') is not None and touch.ud['np_start'] - touch.y > dp(90) \
                and not self.slider.collide_point(*touch.pos) and 'spin' not in touch.ud:  # spinning the cover isn't a swipe
            self.close()
            return True
        return super().on_touch_up(touch)
