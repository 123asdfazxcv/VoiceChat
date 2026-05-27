"""Music panel — side-by-side cover+info, 5-button controls, danmaku overlay."""

import hashlib
import os
import random
import tempfile
import threading
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QColor, QPainter, QPixmap, QIcon
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QSlider, QListWidget, QListWidgetItem,
    QSizePolicy, QFrame,
)

from voice_chat.icons import get_icon

FALLBACK_COMMENTS = [
    "😭 每次听这首歌都想哭", "💿 黑胶音质真的太好了",
    "2025年还在听这首歌", "🎵 旋律刻进DNA了",
    "✨ 经典就是经典", "❤️ 循环了一整天",
    "前奏一响就回不去了", "听了十年了还是好听",
]


class MusicPanel(QWidget):
    """Music panel — side-by-side cover+info, 5-button controls, danmaku overlay."""

    play_toggled = pyqtSignal()
    pause_toggled = pyqtSignal()
    next_track = pyqtSignal()
    prev_track = pyqtSignal()
    volume_changed = pyqtSignal(int)
    volume_muted = pyqtSignal(bool)
    search_requested = pyqtSignal(str)
    song_clicked = pyqtSignal(int)
    load_tab_content = pyqtSignal(str)
    lyrics_clicked = pyqtSignal()
    seek_requested = pyqtSignal(int)
    like_toggled = pyqtSignal(bool)
    mode_changed = pyqtSignal(str)
    rewind = pyqtSignal()
    forward = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("musicPanel")
        self.setFixedWidth(400)
        self._collapsed = False
        self._playing = False
        self._danmaku_on = True
        self._danmaku_texts = list(FALLBACK_COMMENTS)
        self._danmaku_items = []
        self._current_songs = []
        self._mode = "list_repeat"
        self._liked = False
        self._duration_ms = 0
        self._seeking = False
        self._muted = False
        self._pre_mute_vol = 80
        self._cover_size = 100
        self._setup_ui()
        self._start_danmaku()

    # ────────────────────────────────────────────── UI ───

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ═══════════ TOP — gradient dark bg ═══════════
        top = QWidget()
        top.setObjectName("musicTop")
        top_lay = QVBoxLayout(top)
        top_lay.setContentsMargins(20, 20, 20, 14)
        top_lay.setSpacing(0)

        # ── Cover + Info row (side-by-side) ──
        cover_row = QHBoxLayout()
        cover_row.setSpacing(16)

        self._cover = QLabel()
        self._cover.setObjectName("albumCover")
        self._cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._cover.setPixmap(get_icon("music", 48).pixmap(48, 48))
        self._cover.setFixedSize(self._cover_size, self._cover_size)
        cover_row.addWidget(self._cover)

        # Info area: song name + artist + action buttons
        info = QVBoxLayout()
        info.setSpacing(4)
        info.addStretch()

        self._track_name = QLabel("Voice Chat")
        self._track_name.setObjectName("trackName")
        self._track_name.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        self._track_name.setWordWrap(True)
        info.addWidget(self._track_name)

        self._track_artist = QLabel("音乐播放器")
        self._track_artist.setObjectName("trackArtist")
        self._track_artist.setFont(QFont("Microsoft YaHei", 11))
        info.addWidget(self._track_artist)

        info.addSpacing(4)

        # Like + Danmaku pill buttons in info area
        info_btns = QHBoxLayout()
        info_btns.setSpacing(6)

        self._like_btn = QPushButton("❤️")
        self._like_btn.setObjectName("infoBtn")
        self._like_btn.setFont(QFont("Microsoft YaHei", 9))
        self._like_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._like_btn.clicked.connect(self._toggle_like)
        info_btns.addWidget(self._like_btn)

        self._dm_toggle = QPushButton("弹幕")
        self._dm_toggle.setObjectName("infoBtn")
        self._dm_toggle.setFont(QFont("Microsoft YaHei", 9))
        self._dm_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self._dm_toggle.clicked.connect(self._toggle_danmaku)
        info_btns.addWidget(self._dm_toggle)

        info_btns.addStretch()
        info.addLayout(info_btns)
        info.addStretch()

        cover_row.addLayout(info, 1)
        top_lay.addLayout(cover_row)

        top_lay.addSpacing(8)

        # ── Lyric line ──
        self._lyric_label = QLabel()
        self._lyric_label.setObjectName("lyricLine")
        self._lyric_label.setFont(QFont("Microsoft YaHei", 11))
        self._lyric_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lyric_label.setWordWrap(False)
        self._lyric_label.setText("")
        top_lay.addWidget(self._lyric_label)

        top_lay.addSpacing(6)

        # ── Danmaku overlay ──
        self._danmaku = _DanmakuOverlay(self)
        self._danmaku.setFixedHeight(48)
        self._danmaku.setVisible(False)
        top_lay.addWidget(self._danmaku)

        # ── Progress bar ──
        self._progress = QSlider(Qt.Orientation.Horizontal)
        self._progress.setRange(0, 1000)
        self._progress.setFixedHeight(20)
        self._progress.setObjectName("progressSlider")
        self._progress.sliderPressed.connect(self._on_seek_press)
        self._progress.sliderMoved.connect(self._on_seek_move)
        self._progress.sliderReleased.connect(self._on_seek_release)
        top_lay.addWidget(self._progress)

        # ── Time labels ──
        time_row = QHBoxLayout()
        time_row.setContentsMargins(0, 0, 0, 0)
        self._time_cur = QLabel("0:00")
        self._time_cur.setObjectName("timeLabel")
        self._time_cur.setFont(QFont("Consolas", 9))
        self._time_total = QLabel("0:00")
        self._time_total.setObjectName("timeLabel")
        self._time_total.setFont(QFont("Consolas", 9))
        self._time_total.setAlignment(Qt.AlignmentFlag.AlignRight)
        time_row.addWidget(self._time_cur)
        time_row.addStretch()
        time_row.addWidget(self._time_total)
        top_lay.addLayout(time_row)

        top_lay.addSpacing(6)

        # ── 5 control buttons ──
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(10)
        ctrl_row.addStretch()

        self._prev_btn = QPushButton()
        self._prev_btn.setObjectName("ctrlBtn")
        self._prev_btn.setFixedSize(40, 40)
        self._prev_btn.setToolTip("上一首")
        self._prev_btn.setIcon(get_icon("prev-track", 18))
        self._prev_btn.clicked.connect(self.prev_track.emit)
        ctrl_row.addWidget(self._prev_btn)

        self._rewind_btn = QPushButton()
        self._rewind_btn.setObjectName("ctrlBtn")
        self._rewind_btn.setFixedSize(40, 40)
        self._rewind_btn.setToolTip("后退5秒")
        self._rewind_btn.setIcon(get_icon("rewind", 18))
        self._rewind_btn.clicked.connect(self.rewind.emit)
        ctrl_row.addWidget(self._rewind_btn)

        self._play_btn = QPushButton()
        self._play_btn.setObjectName("playBtn")
        self._play_btn.setFixedSize(56, 56)
        self._play_btn.setToolTip("播放 / 暂停")
        self._play_btn.setIcon(get_icon("play", 24))
        self._play_btn.clicked.connect(self._on_play_pause)
        ctrl_row.addWidget(self._play_btn)

        self._forward_btn = QPushButton()
        self._forward_btn.setObjectName("ctrlBtn")
        self._forward_btn.setFixedSize(40, 40)
        self._forward_btn.setToolTip("快进5秒")
        self._forward_btn.setIcon(get_icon("forward", 18))
        self._forward_btn.clicked.connect(self.forward.emit)
        ctrl_row.addWidget(self._forward_btn)

        self._next_btn = QPushButton()
        self._next_btn.setObjectName("ctrlBtn")
        self._next_btn.setFixedSize(40, 40)
        self._next_btn.setToolTip("下一首")
        self._next_btn.setIcon(get_icon("next-track", 18))
        self._next_btn.clicked.connect(self.next_track.emit)
        ctrl_row.addWidget(self._next_btn)

        ctrl_row.addStretch()
        top_lay.addLayout(ctrl_row)

        top_lay.addSpacing(6)

        # ── Utility row: mode + volume ──
        util_row = QHBoxLayout()
        util_row.setSpacing(6)

        self._mode_btn = QPushButton()
        self._mode_btn.setObjectName("miniBtn")
        self._mode_btn.setFixedSize(30, 24)
        self._mode_btn.setToolTip("列表循环")
        self._mode_btn.setIcon(get_icon("list-loop", 14))
        self._mode_btn.clicked.connect(self._toggle_mode)
        util_row.addWidget(self._mode_btn)

        util_row.addStretch()

        self._vol_icon = QPushButton()
        self._vol_icon.setObjectName("miniBtn")
        self._vol_icon.setFixedSize(30, 24)
        self._vol_icon.setToolTip("静音")
        self._vol_icon.setIcon(get_icon("volume", 14))
        self._vol_icon.clicked.connect(self._toggle_mute)
        util_row.addWidget(self._vol_icon)

        self._volume = QSlider(Qt.Orientation.Horizontal)
        self._volume.setRange(0, 100)
        self._volume.setValue(80)
        self._volume.setFixedWidth(80)
        self._volume.setObjectName("volumeSlider")
        self._volume.valueChanged.connect(self._on_volume_slide)
        self._volume.sliderReleased.connect(self._on_volume_commit)
        util_row.addWidget(self._volume)

        top_lay.addLayout(util_row)

        root.addWidget(top)

        # ═══════════ COLLAPSE HANDLE ═══════════
        bar = _CollapseHandle(self)
        bar.setObjectName("collapseBar")
        bar.clicked.connect(self._toggle_collapse)
        root.addWidget(bar)

        # ═══════════ BOTTOM — search + song list ═══════════
        self._bottom = QWidget()
        self._bottom.setObjectName("musicBottom")
        bot_lay = QVBoxLayout(self._bottom)
        bot_lay.setContentsMargins(16, 8, 16, 12)
        bot_lay.setSpacing(6)

        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  搜索歌曲、艺人、专辑...")
        self._search.setFont(QFont("Microsoft YaHei", 10))
        self._search.setObjectName("searchInput")
        self._search.returnPressed.connect(
            lambda: self.search_requested.emit(self._search.text()))
        bot_lay.addWidget(self._search)

        # Tabs
        tab_row = QHBoxLayout()
        tab_row.setSpacing(4)
        self._tabs = {}
        for key, label in [
            ("recommend", "推荐"), ("hot", "热榜"),
            ("playlist", "歌单"), ("recent", "最近"),
        ]:
            btn = QPushButton(label)
            btn.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
            btn.setObjectName("tabBtn")
            btn.setCheckable(True)
            if key == "recommend":
                btn.setChecked(True)
            btn.clicked.connect(lambda checked, k=key: self._on_tab(k))
            tab_row.addWidget(btn)
            self._tabs[key] = btn
        bot_lay.addLayout(tab_row)

        # Song list
        self._song_list = QListWidget()
        self._song_list.setFont(QFont("Microsoft YaHei", 10))
        self._song_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._song_list.setIconSize(QSize(36, 36))
        self._song_list.itemClicked.connect(self._on_item)
        self._song_list.setObjectName("songList")
        bot_lay.addWidget(self._song_list, 1)

        root.addWidget(self._bottom)
        self._bottom.setVisible(True)
        self._show_placeholder()

    # ────────────────────────────────────────── ACTIONS ───

    def _toggle_collapse(self):
        self._collapsed = not self._collapsed

        # Animate bottom panel
        if self._collapsed:
            target_h = 0
            target_cover = 140
        else:
            target_h = self._bottom.sizeHint().height() + 20
            target_cover = 100

        # Fade bottom height
        self._bottom_anim = QPropertyAnimation(self._bottom, b"maximumHeight")
        self._bottom_anim.setDuration(300)
        self._bottom_anim.setStartValue(self._bottom.height())
        self._bottom_anim.setEndValue(target_h)
        self._bottom_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._bottom_anim.valueChanged.connect(self._on_bottom_anim)
        self._bottom_anim.finished.connect(lambda: self._bottom.setVisible(not self._collapsed))
        self._bottom.setVisible(True)
        self._bottom_anim.start()

        # Animate cover size
        self._cover_anim = QPropertyAnimation(self._cover, b"minimumSize")
        self._cover_anim.setDuration(300)
        self._cover_anim.setStartValue(QSize(self._cover_size, self._cover_size))
        self._cover_anim.setEndValue(QSize(target_cover, target_cover))
        self._cover_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._cover_anim.start()

        self._cover_size = target_cover

    def _on_bottom_anim(self, val):
        if val < 10:
            self._bottom.setVisible(False)

    def _on_play_pause(self):
        if self._playing:
            self._play_btn.setIcon(get_icon("play", 24))
            self._playing = False
            self._danmaku.setVisible(False)
            self.pause_toggled.emit()
        else:
            self._play_btn.setIcon(get_icon("pause", 24))
            self._playing = True
            if self._danmaku_on:
                self._danmaku.setVisible(True)
            self.play_toggled.emit()

    def set_playing(self, playing):
        self._playing = playing
        self._play_btn.setIcon(get_icon("pause", 24) if playing else get_icon("play", 24))
        self._danmaku.setVisible(playing and self._danmaku_on)

    def _toggle_danmaku(self):
        self._danmaku_on = not self._danmaku_on
        self._dm_toggle.setText("弹幕 开" if self._danmaku_on else "弹幕 关")
        if self._playing:
            self._danmaku.setVisible(self._danmaku_on)

    def _toggle_like(self):
        self._liked = not self._liked
        self._like_btn.setText("❤️" if not self._liked else "💔")
        self.like_toggled.emit(self._liked)

    def set_liked(self, liked):
        self._liked = liked
        self._like_btn.setText("💔" if liked else "❤️")

    def _toggle_mode(self):
        modes = ["list_repeat", "single_repeat", "shuffle"]
        mode_icons = {"list_repeat": "list-loop", "single_repeat": "single-loop", "shuffle": "shuffle"}
        tips = {"list_repeat": "列表循环", "single_repeat": "单曲循环", "shuffle": "随机播放"}
        idx = modes.index(self._mode)
        self._mode = modes[(idx + 1) % 3]
        self._mode_btn.setIcon(get_icon(mode_icons[self._mode], 14))
        self._mode_btn.setToolTip(tips[self._mode])
        self.mode_changed.emit(self._mode)

    def _toggle_mute(self):
        self._muted = not self._muted
        if self._muted:
            self._pre_mute_vol = self._volume.value()
            self._volume.setValue(0)
            self._vol_icon.setIcon(get_icon("volume-mute", 14))
        else:
            self._volume.setValue(self._pre_mute_vol)
            self._vol_icon.setIcon(get_icon("volume", 14))
        self.volume_muted.emit(self._muted)
        self.volume_changed.emit(self._volume.value())

    def _on_volume_slide(self, value):
        if value > 0:
            self._muted = False
            self._pre_mute_vol = value
            self._vol_icon.setIcon(get_icon("volume", 14))
        elif not self._muted:
            self._vol_icon.setIcon(get_icon("volume-mute", 14))

    def _on_volume_commit(self):
        self.volume_changed.emit(self._volume.value())

    @property
    def play_mode(self):
        return self._mode

    def _on_seek_press(self):
        self._seeking = True

    def _on_seek_move(self, pos):
        if self._duration_ms > 0:
            ms = int(pos / 1000.0 * self._duration_ms)
            self._time_cur.setText(self._fmt(ms / 1000))

    def _on_seek_release(self):
        self._seeking = False
        if self._duration_ms > 0:
            ms = int(self._progress.value() / 1000.0 * self._duration_ms)
            self.seek_requested.emit(ms)

    def _on_tab(self, key):
        for k, t in self._tabs.items():
            t.setChecked(k == key)
        self.load_tab_content.emit(key)

    def _on_item(self, item):
        idx = item.data(Qt.ItemDataRole.UserRole)
        if idx is not None and 0 <= idx < len(self._current_songs):
            self.song_clicked.emit(idx)

    def _show_placeholder(self):
        self._song_list.clear()
        self._current_songs = []
        item = QListWidgetItem("  输入关键词搜索，或点击上方标签浏览")
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        item.setForeground(QColor(140, 140, 150))
        item.setFont(QFont("Microsoft YaHei", 9))
        self._song_list.addItem(item)

    # ─────────────────────────────────────────── PUBLIC ───

    def set_songs(self, songs):
        self._song_list.clear()
        self._current_songs = songs
        if not songs:
            self._show_placeholder()
            return
        for i, song in enumerate(songs):
            idx = f"{i + 1:02d}"
            dur = ""
            if song.get("duration", 0) > 0:
                m, s = divmod(song["duration"], 60)
                dur = f"  {m}:{s:02d}"
            text = f"  {idx}    {song['name']}  —  {song['artists']}{dur}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, i)
            item.setSizeHint(QSize(0, 42))
            pic = song.get("pic_url", "")
            if pic:
                self._load_thumbnail(pic, item)
            self._song_list.addItem(item)

    def _load_thumbnail(self, url, item):
        """Download and set a round thumbnail for a list item (async)."""
        thumb_path = os.path.join(
            tempfile.gettempdir(), f"vc_thumb_{hashlib.md5(url.encode()).hexdigest()}.jpg")

        def _download():
            try:
                import urllib.request
                if not os.path.exists(thumb_path):
                    urllib.request.urlretrieve(url, thumb_path)
                pix = QPixmap(thumb_path)
                if not pix.isNull():
                    size = 36
                    rounded = QPixmap(size, size)
                    rounded.fill(Qt.GlobalColor.transparent)
                    p = QPainter(rounded)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing)
                    from PyQt6.QtGui import QBrush
                    p.setBrush(QBrush(pix.scaled(
                        size, size,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.drawEllipse(0, 0, size, size)
                    p.end()
                    if item.listWidget():  # check item still valid
                        QTimer.singleShot(0, lambda: item.setIcon(QIcon(rounded)))
            except Exception:
                pass

        threading.Thread(target=_download, daemon=True).start()

    def set_track(self, name, artists, lyric=""):
        self._track_name.setText(name)
        self._track_artist.setText(artists)
        if lyric:
            self._lyric_label.setText(lyric)

    def set_danmaku_comments(self, comments):
        if comments:
            self._danmaku_texts = comments
        else:
            self._danmaku_texts = list(FALLBACK_COMMENTS)
        for it in self._danmaku_items:
            it["text"] = random.choice(self._danmaku_texts)

    def set_progress(self, pos, duration):
        self._duration_ms = int(duration * 1000)
        if duration > 0 and not self._seeking:
            self._progress.setValue(int(pos / duration * 1000))
        self._time_cur.setText(self._fmt(pos))
        self._time_total.setText(self._fmt(duration))

    @staticmethod
    def _fmt(sec):
        m, s = divmod(int(sec), 60)
        return f"{m}:{s:02d}"

    def set_cover(self, url):
        if not url:
            return
        cover_path = os.path.join(
            tempfile.gettempdir(), f"vc_cover_{hashlib.md5(url.encode()).hexdigest()}.jpg")
        size = self._cover_size  # capture current size

        def _download():
            try:
                import urllib.request
                if not os.path.exists(cover_path):
                    urllib.request.urlretrieve(url, cover_path)
                pix = QPixmap(cover_path)
                if not pix.isNull():
                    rounded = QPixmap(size, size)
                    rounded.fill(Qt.GlobalColor.transparent)
                    p = QPainter(rounded)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing)
                    from PyQt6.QtGui import QBrush
                    p.setBrush(QBrush(pix.scaled(
                        size, size,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.drawEllipse(0, 0, size, size)
                    p.end()
                    QTimer.singleShot(0, lambda: self._cover.setPixmap(rounded))
            except Exception:
                pass

        threading.Thread(target=_download, daemon=True).start()

    # ─────────────────────────────────────────── DANMAKU ───

    def _start_danmaku(self):
        colors = [QColor(255, 255, 255, 160), QColor(200, 220, 255, 150)]
        for _ in range(10):
            self._danmaku_items.append({
                "text": random.choice(self._danmaku_texts),
                "x": random.randint(20, 400),
                "y": random.randint(2, 40),
                "speed": random.uniform(0.3, 0.7),
                "color": random.choice(colors),
            })
        self._dm_timer = QTimer(self)
        self._dm_timer.timeout.connect(self._update_danmaku)
        self._dm_timer.start(33)

    def _update_danmaku(self):
        if not self._danmaku_on or not self._playing:
            return
        for it in self._danmaku_items:
            it["x"] -= it["speed"]
            if it["x"] < -280:
                it["x"] = random.randint(400, 600)
                it["y"] = random.randint(2, 40)
                it["text"] = random.choice(self._danmaku_texts)
        self._danmaku.set_items(self._danmaku_items)
        self._danmaku.update()


# ═══════════════════════════════════════ WIDGETS ═══════════════════════════════

class _CollapseHandle(QWidget):
    """Thin handle bar with centered dot — click to collapse/expand."""
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(16)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        self.clicked.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        dot_w, dot_h = 28, 4
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(128, 128, 128, 50))
        p.drawRoundedRect((w - dot_w) // 2, 6, dot_w, dot_h, 2, 2)
        p.end()


class _DanmakuOverlay(QWidget):
    """Transparent danmaku overlay — full-width scrolling text."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_items(self, items):
        self._items = items

    def paintEvent(self, event):
        if not self._items:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(QFont("Microsoft YaHei", 10))
        for it in self._items:
            p.setPen(it["color"])
            p.drawText(int(it["x"]), it["y"] + 12, it["text"])
        p.end()
