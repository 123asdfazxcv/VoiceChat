"""Main window — collapsible music panel (left) + chat panel (right)."""

import os
import sys
import threading

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QFont, QIcon, QPixmap, QPainter
from PyQt6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMenu, QProgressBar, QPushButton, QSystemTrayIcon, QScrollArea,
    QVBoxLayout, QWidget, QFrame,
)

_tools_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _tools_dir not in sys.path:
    sys.path.insert(0, _tools_dir)

from .chat_widget import ChatWidget
from .settings_dialog import SettingsDialog
from .worker import ConversationWorker
from .music_panel import MusicPanel
from voice_chat.icons import get_icon
from voice_chat.music_backend import get_backend
from voice_chat.player import play_url, stop_playback as music_stop

STATUS_COLORS = {
    "idle":          ("#E81123", "等待说话..."),
    "loading":       ("#FF8C00", "加载模型中..."),
    "listening":     ("#107C10", "正在聆听..."),
    "transcribing":  ("#FFB900", "转写中..."),
    "thinking":      ("#0078D4", "思考/执行中..."),
    "speaking":      ("#886CE4", "语音回复中..."),
    "paused":        ("#999999", "已暂停"),
    "running_tool":  ("#FF8C00", "执行工具中..."),
}


class MainWindow(QMainWindow):
    _music_ready = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._music_ready.connect(self._on_music_ready)
        self.setWindowTitle("Voice Chat")
        self.setMinimumSize(700, 560)
        self.resize(1020, 680)

        from voice_chat.config import load_config
        self._cfg = load_config()
        self._current_theme = self._cfg.get("theme", "t1_vintage")

        # Music backend
        self._music_backend = None
        self._current_playlist = []
        self._current_track_idx = -1
        self._current_music_tab = "recommend"
        self._playing = False
        self._volume = 0.8  # default volume
        self._lyrics_cache = []  # list[tuple[float, str]] — (time_sec, text)
        self._liked_songs = self._load_liked_songs()
        self._elapsed = 0
        self._track_duration = 0
        self._seek_target = -1
        self._playback_gen = 0
        self._paused_elapsed = 0  # save position on pause for resume

        # Progress timer
        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(400)
        self._progress_timer.timeout.connect(self._on_progress_tick)

        self._apply_theme()
        self._setup_ui()
        self._setup_tray()
        self._init_music_backend()

        from voice_chat.config import is_first_run
        if is_first_run():
            self._show_settings(first_run=True)

        self._worker = None
        self._start_worker()

    def _apply_theme(self):
        from voice_chat.themes import get_stylesheet
        qss = get_stylesheet(self._current_theme)
        QApplication.instance().setStyleSheet(qss)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # === LEFT: Collapsible Music Panel ===
        self._music = MusicPanel()
        self._music.setMinimumWidth(0)
        self._music.song_clicked.connect(self._on_song_clicked)
        self._music.search_requested.connect(self._on_music_search)
        self._music.load_tab_content.connect(self._on_load_tab)
        self._music.next_track.connect(self._on_next_track)
        self._music.prev_track.connect(self._on_prev_track)
        self._music.play_toggled.connect(self._on_music_resume)
        self._music.pause_toggled.connect(self._on_music_pause)
        self._music.volume_changed.connect(self._on_volume_changed)
        self._music.volume_muted.connect(self._on_volume_muted)
        self._music.lyrics_clicked.connect(self._show_full_lyrics)
        self._music.seek_requested.connect(self._on_seek)
        self._music.like_toggled.connect(self._on_like_toggled)
        self._music.mode_changed.connect(self._on_mode_changed)
        self._music.rewind.connect(self._on_rewind)
        self._music.forward.connect(self._on_forward)
        self._music_expanded = True
        root.addWidget(self._music)

        # Thin toggle strip when collapsed
        self._music_toggle_bar = QFrame()
        self._music_toggle_bar.setFixedWidth(4)
        self._music_toggle_bar.setCursor(Qt.CursorShape.PointingHandCursor)
        self._music_toggle_bar.mousePressEvent = lambda e: self._toggle_music_panel()
        self._music_toggle_bar.setVisible(False)
        root.addWidget(self._music_toggle_bar)

        # === RIGHT: Chat Panel ===
        chat_wrapper = QWidget()
        chat_wrapper.setObjectName("chatPanel")
        chat_layout = QVBoxLayout(chat_wrapper)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        # Header
        chat_header = QWidget()
        chat_header.setObjectName("chatHeader")
        ch = QHBoxLayout(chat_header)
        ch.setContentsMargins(12, 8, 12, 8)

        # Music toggle button
        self._music_toggle_btn = QPushButton()
        self._music_toggle_btn.setFixedSize(32, 28)
        self._music_toggle_btn.setToolTip("显示/隐藏音乐面板")
        self._music_toggle_btn.setIcon(get_icon("headphones", 18))
        self._music_toggle_btn.clicked.connect(self._toggle_music_panel)
        self._music_toggle_btn.setStyleSheet(
            "QPushButton { border: none; background: transparent; }"
            "QPushButton:hover { opacity: 0.8; }"
        )
        ch.addWidget(self._music_toggle_btn)

        self._login_netease_btn = QPushButton("🔑 登录")
        self._login_netease_btn.setFont(QFont("Microsoft YaHei", 8))
        self._login_netease_btn.setFixedHeight(24)
        self._login_netease_btn.setToolTip("登录网易云音乐（扫码一次即可）")
        self._login_netease_btn.clicked.connect(self._show_music_login)
        ch.addWidget(self._login_netease_btn)

        self._chat_title = QLabel("AI 语音助手")
        self._chat_title.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        ch.addWidget(self._chat_title)
        ch.addStretch()

        self._lyrics_btn = QPushButton(" 歌词")
        self._lyrics_btn.setFont(QFont("Microsoft YaHei", 9))
        self._lyrics_btn.setIcon(get_icon("lyrics", 14))
        self._lyrics_btn.clicked.connect(self._show_full_lyrics)
        ch.addWidget(self._lyrics_btn)

        # Immersive mode toggle
        self._immersive_btn = QPushButton("🎧 沉浸")
        self._immersive_btn.setFont(QFont("Microsoft YaHei", 9))
        self._immersive_btn.setFixedHeight(24)
        self._immersive_btn.setToolTip("沉浸模式：不监听语音，随心唱歌")
        self._immersive_btn.setCheckable(True)
        self._immersive_btn.toggled.connect(self._on_immersive_toggled)
        ch.addWidget(self._immersive_btn)
        chat_layout.addWidget(chat_header)

        # Chat messages
        self._chat = ChatWidget()
        chat_layout.addWidget(self._chat, 1)

        # Status
        status_layout = QHBoxLayout()
        status_layout.setContentsMargins(12, 3, 12, 3)
        self._status_dot = QLabel("●")
        self._status_dot.setFont(QFont("Arial", 9))
        self._status_dot.setFixedWidth(14)
        status_layout.addWidget(self._status_dot)
        self._status_text = QLabel("就绪")
        self._status_text.setFont(QFont("Microsoft YaHei", 9))
        status_layout.addWidget(self._status_text)
        status_layout.addStretch()
        chat_layout.addLayout(status_layout)

        # Mic bar
        self._mic_bar = QProgressBar()
        self._mic_bar.setRange(0, 100)
        self._mic_bar.setValue(0)
        self._mic_bar.setMaximumHeight(4)
        self._mic_bar.setTextVisible(False)
        chat_layout.addWidget(self._mic_bar)

        # Input
        input_layout = QHBoxLayout()
        input_layout.setContentsMargins(10, 6, 10, 4)
        self._text_input = QLineEdit()
        self._text_input.setPlaceholderText("输入文字与 AI 交流...")
        self._text_input.setFont(QFont("Microsoft YaHei", 10))
        self._text_input.returnPressed.connect(self._on_send_text)
        input_layout.addWidget(self._text_input, 1)
        send_btn = QPushButton("发送")
        send_btn.setObjectName("sendBtn")
        send_btn.clicked.connect(self._on_send_text)
        input_layout.addWidget(send_btn)
        chat_layout.addLayout(input_layout)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(10, 2, 10, 8)
        btn_layout.setSpacing(5)
        self._interrupt_btn = QPushButton("打断")
        self._interrupt_btn.setEnabled(False)
        self._interrupt_btn.clicked.connect(self._on_interrupt)
        btn_layout.addWidget(self._interrupt_btn)
        self._reset_btn = QPushButton("重置")
        self._reset_btn.clicked.connect(self._on_reset)
        btn_layout.addWidget(self._reset_btn)
        self._save_btn = QPushButton("保存")
        self._save_btn.clicked.connect(self._on_save_history)
        btn_layout.addWidget(self._save_btn)
        btn_layout.addStretch()
        self._mic_toggle = QPushButton("暂停监听")
        self._mic_toggle.setObjectName("micToggle")
        self._mic_toggle.setCheckable(True)
        self._mic_toggle.toggled.connect(self._on_toggle_mic)
        btn_layout.addWidget(self._mic_toggle)
        settings_btn = QPushButton(" 设置")
        settings_btn.setIcon(get_icon("settings", 14))
        settings_btn.clicked.connect(self._on_settings)
        btn_layout.addWidget(settings_btn)
        chat_layout.addLayout(btn_layout)

        root.addWidget(chat_wrapper, 1)

    # === Music Backend ===
    def _init_music_backend(self):
        """Start the Netease API server and connect music panel."""
        threading.Thread(target=self._start_music_backend, daemon=True).start()

    def _start_music_backend(self):
        try:
            self._music_backend = get_backend()
            self._music_backend.start()
            self._music_ready.emit()
        except Exception as e:
            self._chat.add_message("system", f"音乐服务启动失败: {e}")

    def _on_music_ready(self):
        if not self._music_backend or not self._music_backend.is_ready:
            err = getattr(self._music_backend, '_last_error', None) or "未知原因"
            self._chat.add_message("system", f"音乐服务启动失败: {err}")
            return
        self._chat.add_message("system", "🎵 网易云音乐服务已就绪")
        self._on_load_tab("recommend")
        self._update_login_btn()


    def _play_track(self, index, seek=0):
        """Play a track from the current playlist by index."""
        if not self._current_playlist:
            return
        if index < 0 or index >= len(self._current_playlist):
            return
        if not self._music_backend or not self._music_backend.is_ready:
            return
        track = self._current_playlist[index]
        self._current_track_idx = index
        self._elapsed = seek
        self._paused_elapsed = 0
        self._track_duration = track.get("duration", 0)
        self._seek_target = -1
        self._playback_gen += 1
        gen = self._playback_gen

        # Kill previous playback
        from voice_chat.player import stop_playback
        stop_playback()

        # Update now-playing + cover + liked state
        self._music.set_track(track["name"], track["artists"])
        self._music.set_liked(track["id"] in self._liked_songs)
        if track.get("pic_url"):
            self._music.set_cover(track["pic_url"])

        # Show initial progress immediately (don't wait for tick)
        self._music.set_progress(seek, self._track_duration)

        self._chat.add_message("system", f"🎵 {track['name']} — {track['artists']}")

        # Start progress timer
        self._progress_timer.start()

        # Get play URL and start playback
        url = self._music_backend.get_song_url(track["id"], server=track.get("_server"))
        if not url:
            self._chat.add_message("system", "⚠ 无法获取播放地址（VIP/登录）")
            self._progress_timer.stop()
            return

        # Fetch real comments for danmaku + lyrics
        def load_meta():
            try:
                comments = self._music_backend.get_comments(track["id"], limit=30)
                if comments:
                    self._music.set_danmaku_comments(comments)
                lyrics = self._music_backend.get_lyrics(track["id"], server=track.get("_server"))
                if lyrics:
                    self._lyrics_cache = lyrics
                    QTimer.singleShot(0, lambda: self._music.set_track(
                        track["name"], track["artists"], lyrics[0][1] if lyrics else ""))
            except Exception:
                pass
        threading.Thread(target=load_meta, daemon=True).start()

        # Playback with volume + seek support
        def play():
            self._playing = True
            self._music.set_playing(True)
            if self._playback_gen != gen:
                return  # stale — track changed before playback started
            play_url(url, volume=self._volume, seek=seek)
            if self._playback_gen != gen:
                return  # stale playback
            self._playing = False
            self._music.set_playing(False)
            QTimer.singleShot(0, self._progress_timer.stop)
            self._elapsed = 0
            if self._seek_target >= 0 or self._playback_gen != gen:
                return
            mode = self._music.play_mode
            if mode == "single_repeat":
                QTimer.singleShot(0, lambda: self._play_track(index))
            elif index + 1 < len(self._current_playlist):
                QTimer.singleShot(0, lambda: self._play_track(index + 1))
            elif mode == "list_repeat":
                QTimer.singleShot(0, lambda: self._play_track(0))

        threading.Thread(target=play, daemon=True).start()

    def _search_and_play(self, query, _retry=0):
        """Search and play — tries multiple results if first is VIP-only."""
        if not self._music_backend or not self._music_backend.is_ready:
            if _retry == 0:
                self._chat.add_message("system", "音乐服务启动中，请稍候...")
                self._init_music_backend()
            if _retry < 8:
                delay = min(500 * (2 ** _retry), 5000)  # 0.5s→1s→2s→4s→5s...
                QTimer.singleShot(delay, lambda: self._search_and_play(query, _retry + 1))
                return
            self._chat.add_message("system", "音乐服务启动超时，请检查 Node.js 是否已安装")
            return

        self._chat.add_message("system", f"🔍 搜索: {query}...")
        results = self._music_backend.search(query, limit=15)
        if not results:
            self._chat.add_message("system", f"未找到: {query}")
            return

        self._current_playlist = results
        self._music.set_songs(results)

        for i, song in enumerate(results):
            url = self._music_backend.get_song_url(song["id"], server=song.get("_server"))
            if url:
                self._play_track(i)
                return

        self._chat.add_message("system", "⚠ 搜索结果均为VIP歌曲，无法免费播放。试试搜索其他关键词。")

    # === Immersive mode ===
    def _on_immersive_toggled(self, checked):
        if checked:
            self._immersive_btn.setText("🎧 沉浸中")
            self._chat.add_message("system", "已进入沉浸模式，AI 不再监听语音。点击按钮或暂停音乐退出。")
        else:
            self._immersive_btn.setText("🎧 沉浸")
            self._chat.add_message("system", "已退出沉浸模式，语音识别已恢复。")
        if self._worker:
            self._worker.set_immersive_mode(checked)

    # === Music panel toggle ===
    def _toggle_music_panel(self):
        if self._music_expanded:
            self._music.setVisible(False)
            self._music_toggle_bar.setVisible(True)
            self._music_expanded = False
            self.resize(self.width() - 400, self.height())
        else:
            self._music.setVisible(True)
            self._music_toggle_bar.setVisible(False)
            self._music_expanded = True
            self.resize(self.width() + 400, self.height())

    # === Music voice commands ===
    def _on_music_command(self, cmd):
        if cmd.startswith("search_and_play:"):
            keyword = cmd.split(":", 1)[1]
            self._search_and_play(keyword)
        # -- play / pause / next / prev --
        elif cmd in ("music_play", "play"):
            if self._current_playlist and self._current_track_idx >= 0:
                self._play_track(self._current_track_idx, seek=self._paused_elapsed)
            else:
                self._chat.add_message("system", "请先说'播放xxx'来搜索歌曲")
        elif cmd in ("music_pause", "pause"):
            self._on_music_pause()
        elif cmd in ("music_next", "next"):
            self._on_next_track()
        elif cmd in ("music_prev", "prev"):
            self._on_prev_track()
        # -- panel visibility --
        elif cmd in ("music_show", "show_panel"):
            if not self._music_expanded:
                self._toggle_music_panel()
        elif cmd in ("music_hide", "hide_panel"):
            if self._music_expanded:
                self._toggle_music_panel()
        # -- danmaku --
        elif cmd in ("danmaku_toggle",):
            self._music._toggle_danmaku()
        elif cmd in ("danmaku_on",):
            if not self._music._danmaku_on:
                self._music._toggle_danmaku()
        elif cmd in ("danmaku_off",):
            if self._music._danmaku_on:
                self._music._toggle_danmaku()
        # -- like / unlike --
        elif cmd == "like":
            if not self._music._liked:
                self._music._toggle_like()
                self._chat.add_message("system", "❤ 已收藏")
        elif cmd == "unlike":
            if self._music._liked:
                self._music._toggle_like()
                self._chat.add_message("system", "已取消收藏")
        # -- volume --
        elif cmd == "volume_up":
            new_vol = min(100, int(self._volume * 100) + 10)
            self._volume = new_vol / 100.0
            self._music._volume.setValue(new_vol)
            from voice_chat.player import set_volume
            set_volume(self._volume)
            self._chat.add_message("system", f"🔊 音量: {new_vol}")
        elif cmd == "volume_down":
            new_vol = max(0, int(self._volume * 100) - 10)
            self._volume = new_vol / 100.0
            self._music._volume.setValue(new_vol)
            from voice_chat.player import set_volume
            set_volume(self._volume)
            self._chat.add_message("system", f"🔉 音量: {new_vol}")
        elif cmd.startswith("set_volume:"):
            try:
                vol = int(cmd.split(":", 1)[1])
                vol = max(0, min(100, vol))
                self._volume = vol / 100.0
                self._music._volume.setValue(vol)
                from voice_chat.player import set_volume
                set_volume(self._volume)
                self._chat.add_message("system", f"🔊 音量已设为: {vol}")
            except ValueError:
                pass
        # -- seek --
        elif cmd == "seek_forward":
            self._on_forward()
        elif cmd == "seek_backward":
            self._on_rewind()
        # -- lyrics --
        elif cmd == "show_lyrics":
            self._show_full_lyrics()
        # -- play mode --
        elif cmd in ("mode_loop", "mode_single", "mode_shuffle"):
            target = {"mode_loop": "list_repeat", "mode_single": "single_repeat", "mode_shuffle": "shuffle"}[cmd]
            modes = ["list_repeat", "single_repeat", "shuffle"]
            cur_idx = modes.index(self._music._mode)
            target_idx = modes.index(target)
            toggles = (target_idx - cur_idx) % 3
            for _ in range(toggles):
                self._music._toggle_mode()

    def _on_song_clicked(self, idx):
        """User clicked a song or playlist in the list."""
        if idx < 0 or idx >= len(self._current_playlist):
            return
        item = self._current_playlist[idx]

        # If this is a playlist (has 'count' in artists), load its songs
        if "首" in item.get("artists", ""):
            self._chat.add_message("system", f"加载歌单: {item['name']}...")
            try:
                songs = self._music_backend.get_playlist_songs(item["id"])
                if songs:
                    self._current_playlist = songs
                    self._music.set_songs(songs)
                    self._chat.add_message("system", f"歌单 {item['name']}: {len(songs)} 首")
                else:
                    self._chat.add_message("system", "歌单加载失败（可能需要登录）")
            except Exception as e:
                self._chat.add_message("system", f"加载失败: {e}")
            return

        # Normal song — play it
        self._play_track(idx)

    def _on_load_tab(self, key):
        """Load content for a navigation tab using working API endpoints."""
        self._current_music_tab = key
        if not self._music_backend or not self._music_backend.is_ready:
            self._chat.add_message("system", "音乐服务启动中...")
            return
        try:
            if key == "recommend":
                # Use search with popular keywords (top/list requires login)
                songs = self._music_backend.search("热门歌曲", limit=30)
                if not songs:
                    songs = self._music_backend.search("周杰伦", limit=30)
                self._music.set_songs(songs)
                self._current_playlist = songs
            elif key == "hot":
                songs = self._music_backend.search("新歌", limit=30)
                if not songs:
                    songs = self._music_backend.search("热歌", limit=30)
                self._music.set_songs(songs)
                self._current_playlist = songs
            elif key == "playlist":
                playlists = self._music_backend.get_playlists(limit=30)
                if playlists:
                    self._music.set_songs([
                        {"name": p["name"], "artists": f"{p['count']}首",
                         "id": p["id"], "album": "", "duration": 0}
                        for p in playlists
                    ])
                    self._current_playlist = [
                        {"name": p["name"], "artists": f"{p['count']}首",
                         "id": p["id"], "album": "", "duration": 0}
                        for p in playlists
                    ]
                else:
                    songs = self._music_backend.search("经典老歌", limit=30)
                    self._music.set_songs(songs)
                    self._current_playlist = songs
            elif key == "recent":
                songs = self._music_backend.search("最新歌曲", limit=30)
                if not songs:
                    songs = self._music_backend.search("新歌推荐", limit=30)
                self._music.set_songs(songs)
                self._current_playlist = songs
        except Exception as e:
            self._chat.add_message("system", f"加载失败: {e}")

    def _on_next_track(self):
        if self._current_playlist and self._current_track_idx >= 0:
            mode = self._music.play_mode
            if mode == "shuffle":
                import random
                nxt = random.randrange(len(self._current_playlist))
            elif mode == "single_repeat":
                nxt = self._current_track_idx
            else:
                nxt = (self._current_track_idx + 1) % len(self._current_playlist)
            self._play_track(nxt)

    def _on_prev_track(self):
        if self._current_playlist and self._current_track_idx >= 0:
            mode = self._music.play_mode
            if mode == "shuffle":
                import random
                prev = random.randrange(len(self._current_playlist))
            else:
                prev = (self._current_track_idx - 1) % len(self._current_playlist)
            self._play_track(prev)

    def _on_music_search(self, query):
        """Search and show results in the song list."""
        if not query.strip():
            return
        if not self._music_backend or not self._music_backend.is_ready:
            self._chat.add_message("system", "音乐服务启动中...")
            return
        results = self._music_backend.search(query, limit=30)
        self._current_playlist = results
        self._music.set_songs(results)
        if results:
            self._chat.add_message("system", f"找到 {len(results)} 首，点击播放")
        else:
            self._chat.add_message("system", f"未找到: {query}")

    def _on_tts_active_changed(self, active):
        """Pause music when TTS starts, resume when TTS ends."""
        if active:
            self._was_playing_before_tts = self._playing
            if self._playing:
                self._on_music_pause()
        else:
            if getattr(self, '_was_playing_before_tts', False):
                self._was_playing_before_tts = False
                self._on_music_resume()

    def _on_music_pause(self):
        """Pause music playback — save position for resume."""
        self._paused_elapsed = self._elapsed
        from voice_chat.player import stop_playback
        stop_playback()
        self._playing = False
        self._music.set_playing(False)
        self._progress_timer.stop()

    def _on_music_resume(self):
        """Resume playback from saved position."""
        if (self._current_playlist
                and 0 <= self._current_track_idx < len(self._current_playlist)):
            self._play_track(self._current_track_idx, seek=self._paused_elapsed)
        elif self._current_playlist:
            self._play_track(0)
        else:
            self._chat.add_message("system", "没有正在播放的歌曲")

    def _on_volume_changed(self, vol):
        """Volume slider changed (0-100). Changes in real-time via streaming callback."""
        self._volume = vol / 100.0
        from voice_chat.player import set_volume
        set_volume(self._volume)

    def _on_volume_muted(self, muted):
        """Volume mute toggled."""
        if muted:
            self._chat.add_message("system", "🔇 已静音")
        else:
            self._chat.add_message("system", f"🔊 音量: {int(self._volume * 100)}")

    def _on_seek(self, ms):
        """User dragged progress slider — restart playback from position."""
        if self._playing and self._current_track_idx >= 0:
            self._seek_target = ms
            from voice_chat.player import stop_playback
            stop_playback()
            self._play_track(self._current_track_idx, seek=ms / 1000.0)

    def _on_rewind(self):
        """User pressed rewind — seek backward 5 seconds."""
        if self._playing and self._current_track_idx >= 0:
            new_pos = max(0, self._elapsed - 5)
            self._seek_target = new_pos
            from voice_chat.player import stop_playback
            stop_playback()
            self._play_track(self._current_track_idx, seek=new_pos)

    def _on_forward(self):
        """User pressed forward — seek forward 5 seconds."""
        if self._playing and self._current_track_idx >= 0:
            new_pos = min(self._track_duration, self._elapsed + 5)
            self._seek_target = new_pos
            from voice_chat.player import stop_playback
            stop_playback()
            self._play_track(self._current_track_idx, seek=new_pos)

    def _on_like_toggled(self, liked):
        """User toggled the like button on current track."""
        if self._current_track_idx < 0 or not self._current_playlist:
            return
        track = self._current_playlist[self._current_track_idx]
        if liked:
            self._liked_songs.add(track["id"])
        else:
            self._liked_songs.discard(track["id"])
        self._save_liked_songs()

    def _on_mode_changed(self, mode):
        labels = {"list_repeat": "列表循环", "single_repeat": "单曲循环", "shuffle": "随机播放"}
        self._chat.add_message("system", f"播放模式: {labels.get(mode, mode)}")

    def _on_progress_tick(self):
        if self._playing:
            self._elapsed += 0.4
            self._music.set_progress(self._elapsed, self._track_duration)
            self._update_lyric_line()

    def _find_lyric_index(self):
        """Find the current lyric line index based on elapsed time. Returns -1 if none."""
        if not self._lyrics_cache:
            return -1
        import bisect
        times = [t for t, _ in self._lyrics_cache]
        idx = bisect.bisect_right(times, self._elapsed) - 1
        return idx

    def _update_lyric_line(self):
        if not self._lyrics_cache or self._current_track_idx < 0:
            return
        idx = self._find_lyric_index()
        if idx >= 0:
            track = self._current_playlist[self._current_track_idx]
            self._music.set_track(track["name"], track["artists"], self._lyrics_cache[idx][1])

    def _load_liked_songs(self):
        import json
        path = os.path.expanduser("~/.voice_chat_likes.json")
        try:
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    return set(json.load(f))
        except Exception:
            pass
        return set()

    def _save_liked_songs(self):
        import json
        path = os.path.expanduser("~/.voice_chat_likes.json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(list(self._liked_songs), f)
        except Exception:
            pass

    def _show_full_lyrics(self):
        """Show full-screen scrolling lyrics overlay with real-time sync."""
        if not self._lyrics_cache:
            self._chat.add_message("system", "暂无歌词")
            return
        track = self._current_playlist[self._current_track_idx] if self._current_track_idx >= 0 else None
        overlay = _LyricsOverlay(
            self._lyrics_cache, self._current_theme,
            elapsed_getter=lambda: self._elapsed,
            track_name=track["name"] if track else "",
            track_artist=track["artists"] if track else "",
            parent=self,
        )
        overlay.exec()

    # === Netease Login ===

    def _update_login_btn(self):
        if self._music_backend and self._music_backend.is_logged_in:
            self._login_netease_btn.setText("🔑 已登录")
            self._login_netease_btn.setToolTip("已登录网易云音乐（可点击重新登录）")
        elif self._music_backend and self._music_backend.is_anonymous:
            self._login_netease_btn.setText("🔑 登录")
            self._login_netease_btn.setToolTip("当前为匿名登录，扫码登录后可解锁完整功能")

    def _show_music_login(self):
        if not self._music_backend or not self._music_backend.is_ready:
            self._chat.add_message("system", "音乐服务未就绪，请稍候...")
            return
        dlg = _NeteaseLoginDialog(self._music_backend, self._current_theme, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._login_netease_btn.setText("🔑 已登录")
            self._login_netease_btn.setEnabled(True)
            self._chat.add_message("system", "✅ 网易云音乐登录成功，正在加载歌单...")
            # Switch to playlist tab — the most visible change after login
            self._music._on_tab("playlist")

    # === Tray ===
    def _setup_tray(self):
        self._tray = QSystemTrayIcon(self)
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#0078D4"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(4, 4, 24, 24)
        painter.end()
        self._tray.setIcon(QIcon(pixmap))
        self._tray.setToolTip("Voice Chat")
        tray_menu = QMenu()
        show_action = QAction("显示窗口", self)
        show_action.triggered.connect(self._show_from_tray)
        tray_menu.addAction(show_action)
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self._quit_app)
        tray_menu.addAction(quit_action)
        self._tray.setContextMenu(tray_menu)
        self._tray.activated.connect(
            lambda reason: self._show_from_tray()
            if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None
        )
        self._tray.setVisible(True)

    def _show_from_tray(self):
        self.show(); self.raise_(); self.activateWindow()

    def closeEvent(self, event):
        event.ignore(); self.hide()

    def _quit_app(self):
        if self._worker:
            self._worker.stop(); self._worker.wait(3000)
        self._tray.hide(); QApplication.quit()

    # === Worker ===
    def _start_worker(self):
        if self._worker:
            self._worker.stop(); self._worker.wait(3000)
        self._worker = ConversationWorker(
            device=self._cfg.get("device"),
            model=self._cfg.get("model") or None,
            voice=self._cfg.get("voice") or None,
            rate=self._cfg.get("rate", "+10%"),
            volume=self._cfg.get("volume", 80),
            mic_gain=self._cfg.get("mic_gain", 100),
        )
        self._worker.state_changed.connect(self._on_state_changed)
        self._worker.message_added.connect(self._on_message)
        self._worker.mic_level.connect(self._on_mic_level)
        self._worker.error_occurred.connect(self._on_error)
        self._worker.tool_used.connect(self._on_tool_used)
        self._worker.music_command.connect(self._on_music_command)
        self._worker.tts_active_changed.connect(self._on_tts_active_changed)
        self._worker.tool_approval_requested.connect(self._on_tool_approval_requested)
        self._worker.start()

    def _on_send_text(self):
        text = self._text_input.text().strip()
        if not text or not self._worker: return
        self._text_input.clear()
        if self._mic_toggle.isChecked():
            self._mic_toggle.setChecked(False)
        self._worker.submit_text(text)

    def _on_state_changed(self, state):
        color, text = STATUS_COLORS.get(state, ("#999", state))
        self._status_dot.setStyleSheet(f"color: {color};")
        self._status_text.setText(text)
        self._interrupt_btn.setEnabled(state == "speaking")

    def _on_message(self, role, text):
        self._chat.add_message(role, text)

    def _on_mic_level(self, level):
        self._mic_bar.setValue(int(level * 100))

    def _on_error(self, msg):
        self._chat.add_message("system", f"[错误] {msg}")

    def _on_tool_used(self, name, args_str, result_str):
        if name:
            self._chat.add_message("tool", f"{name}\n{args_str}\n{result_str}")

    def _on_tool_approval_requested(self, name, args_display):
        """Show confirmation dialog for high-risk tool calls."""
        from PyQt6.QtWidgets import QMessageBox
        tool_names = {"run_python": "执行 Python 代码", "run_shell": "执行 Shell 命令", "write_file": "写入文件"}
        label = tool_names.get(name, name)
        msg = f"AI 想要 {label}:\n\n{args_display[:400]}\n\n是否允许执行？"
        result = QMessageBox.question(
            self, "工具执行确认", msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        approved = (result == QMessageBox.StandardButton.Yes)
        self._worker.approve_tool(approved)
    def _on_interrupt(self):
        if self._worker: self._worker.interrupt()

    def _on_reset(self):
        self._chat.clear(); self._start_worker()
        self._chat.add_message("system", "对话已重置。")

    def _on_save_history(self):
        import json
        from datetime import datetime
        from .chat_widget import ChatBubble
        path, _ = QFileDialog.getSaveFileName(
            self, "保存历史记录",
            f"VoiceChat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "JSON (*.json);;文本 (*.txt)",
        )
        if not path: return
        messages = []
        for i in range(self._chat._layout.count()):
            item = self._chat._layout.itemAt(i)
            if item and item.widget():
                w = item.widget()
                if isinstance(w, ChatBubble):
                    label = w.findChild(QLabel)
                    if label:
                        messages.append({
                            "role": getattr(w, "bubble_role", "assistant"),
                            "content": label.text(),
                        })
        if not messages: return
        try:
            if path.rsplit(".", 1)[-1].lower() == "json":
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(messages, f, indent=2, ensure_ascii=False)
            else:
                with open(path, "w", encoding="utf-8") as f:
                    for m in messages:
                        role = "你" if m["role"] == "user" else "AI"
                        f.write(f"[{role}]: {m['content']}\n\n")
            self._chat.add_message("system", f"已保存到 {path}")
        except Exception as e:
            self._chat.add_message("system", f"保存失败: {e}")

    def _on_toggle_mic(self, checked):
        if checked:
            self._worker.pause()
            self._mic_toggle.setText("开始监听")
        else:
            self._worker.resume()
            self._mic_toggle.setText("暂停监听")

    def _on_settings(self):
        self._show_settings(first_run=False)

    def _show_settings(self, first_run=False):
        from voice_chat.config import save_config, load_config
        self._cfg = load_config()
        dlg = SettingsDialog(self._cfg, first_run=first_run, parent=self)
        if dlg.exec() == SettingsDialog.DialogCode.Accepted:
            self._cfg = dlg.get_config()
            save_config(self._cfg)
            new_theme = self._cfg.get("theme", "t1_vintage")
            if new_theme != self._current_theme:
                self._current_theme = new_theme
                self._apply_theme()
            if not first_run:
                self._start_worker()


class _LyricsOverlay(QDialog):
    """Full-screen immersive lyrics overlay with real-time sync."""

    PAST_OPACITY = "0.25"
    FUTURE_OPACITY = "0.55"

    def __init__(self, lyrics, theme_key, elapsed_getter=None, track_name="", track_artist="", parent=None):
        super().__init__(parent)
        self._lyrics = lyrics  # list[tuple[float, str]]
        self._elapsed_getter = elapsed_getter or (lambda: 0)
        self._current_idx = -1
        self._labels = []

        from voice_chat.themes import get_theme
        theme = get_theme(theme_key)
        c = theme["colors"]

        self.setWindowTitle("全屏歌词")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setModal(True)

        if parent:
            self.setGeometry(parent.geometry())
        else:
            self.resize(700, 800)

        self.setStyleSheet(f"""
            _LyricsOverlay {{
                background: rgba(0, 0, 0, 0.88);
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header: track info + close ──
        header = QWidget()
        header.setFixedHeight(80)
        header.setStyleSheet(f"background: transparent;")
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(24, 10, 24, 0)

        info = QVBoxLayout()
        info.setSpacing(2)
        name_lbl = QLabel(track_name or "Voice Chat")
        name_lbl.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        name_lbl.setStyleSheet(f"color: {c['fg']}; background: transparent;")
        info.addWidget(name_lbl)
        if track_artist:
            art_lbl = QLabel(track_artist)
            art_lbl.setFont(QFont("Microsoft YaHei", 10))
            art_lbl.setStyleSheet(f"color: {c['fg']}; opacity: 0.6; background: transparent;")
            info.addWidget(art_lbl)
        hlay.addLayout(info)
        hlay.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setFont(QFont("Microsoft YaHei", 16))
        close_btn.setFixedSize(36, 36)
        close_btn.clicked.connect(self._close)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {c['fg_light']};
            border: none; border-radius: 18px; }}
            QPushButton:hover {{ background: rgba(255,255,255,0.1); }}
        """)
        hlay.addWidget(close_btn)
        root.addWidget(header)

        # ── Spacer top (for centering) ──
        root.addStretch(3)

        # ── Lyrics scroll area ──
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self._lyric_widget = QWidget()
        self._lyric_widget.setStyleSheet("background: transparent;")
        lyric_layout = QVBoxLayout(self._lyric_widget)
        lyric_layout.setContentsMargins(40, 0, 40, 0)
        lyric_layout.setSpacing(14)

        accent_color = c.get("accent", "#4A90D9")
        for _time, text in self._lyrics:
            label = QLabel(text)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            label.setFont(QFont("Microsoft YaHei", 16))
            label.setStyleSheet(f"color: rgba(255,255,255,{self.FUTURE_OPACITY}); background: transparent;")
            lyric_layout.addWidget(label)
            self._labels.append(label)

        lyric_layout.addStretch(2)
        self._scroll.setWidget(self._lyric_widget)
        root.addWidget(self._scroll, 8)

        # ── Spacer bottom ──
        root.addStretch(3)

        # ── Hint ──
        hint = QLabel("按 ESC 或点击空白处关闭")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setFont(QFont("Microsoft YaHei", 9))
        hint.setStyleSheet(f"color: rgba(255,255,255,0.25); background: transparent; padding-bottom: 16px;")
        root.addWidget(hint)

        # ── Timer ──
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._sync_position)
        self._timer.start(200)

        # Initial sync
        self._sync_position()

    def _sync_position(self):
        elapsed = self._elapsed_getter()
        import bisect
        times = [t for t, _ in self._lyrics]
        idx = bisect.bisect_right(times, elapsed) - 1

        if idx == self._current_idx:
            return

        # Reset old current
        if 0 <= self._current_idx < len(self._labels):
            self._labels[self._current_idx].setFont(QFont("Microsoft YaHei", 16))
            self._labels[self._current_idx].setStyleSheet(
                f"color: rgba(255,255,255,{self.PAST_OPACITY}); background: transparent;")

        # Highlight new current
        if 0 <= idx < len(self._labels):
            self._labels[idx].setFont(QFont("Microsoft YaHei", 26, QFont.Weight.Bold))
            self._labels[idx].setStyleSheet("color: #4A90D9; background: transparent;")
            self._scroll_to_label(idx)

        self._current_idx = idx

    def _scroll_to_label(self, idx):
        if idx < 0 or idx >= len(self._labels):
            return
        label = self._labels[idx]
        label_pos = label.mapTo(self._lyric_widget, label.rect().topLeft()).y()
        view_height = self._scroll.viewport().height()
        target = label_pos - view_height // 2 + label.height() // 2
        target = max(0, target)

        anim = QPropertyAnimation(self._scroll.verticalScrollBar(), b"value")
        anim.setDuration(350)
        anim.setStartValue(self._scroll.verticalScrollBar().value())
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        anim.start()
        self._scroll_anim = anim  # keep reference

    def mousePressEvent(self, event):
        self._close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._close()
        else:
            super().keyPressEvent(event)

    def _close(self):
        self._timer.stop()
        self.accept()


class _NeteaseLoginDialog(QDialog):
    """QR code login dialog for Netease Cloud Music."""

    def __init__(self, backend, theme_key, parent=None):
        super().__init__(parent)
        self._backend = backend
        self._key = None
        self.setWindowTitle("登录网易云音乐")
        self.setFixedSize(360, 420)
        self.setModal(True)

        from voice_chat.themes import get_theme
        theme = get_theme(theme_key)
        colors = theme["colors"]

        self.setStyleSheet(f"""
            QDialog {{ background: {colors['bg_chat']}; }}
            QLabel {{ color: {colors['fg']}; font-family: "Microsoft YaHei"; }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel("网易云音乐扫码登录")
        title.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        self._qr_label = QLabel()
        self._qr_label.setFixedSize(220, 220)
        self._qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._qr_label.setStyleSheet("background: white; border: 1px solid #ddd; border-radius: 8px;")
        layout.addWidget(self._qr_label, alignment=Qt.AlignmentFlag.AlignCenter)

        self._status = QLabel("正在生成二维码...")
        self._status.setFont(QFont("Microsoft YaHei", 10))
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._status)

        layout.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.setFont(QFont("Microsoft YaHei", 10))
        cancel_btn.setStyleSheet(f"""
            QPushButton {{ background: {colors['bg_dark']}; color: {colors['fg_light']};
            border: none; border-radius: 8px; padding: 8px 24px; }}
            QPushButton:hover {{ opacity: 0.8; }}
        """)
        cancel_btn.clicked.connect(self.reject)
        layout.addWidget(cancel_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self._start_login()

    def _start_login(self):
        try:
            self._key = self._backend.get_qr_key()
            if not self._key:
                self._status.setText("获取二维码失败，请确认API服务正常")
                self._status.setStyleSheet("color: #E81123;")
                return
            qr_data = self._backend.create_qr(self._key)
            if not qr_data or "qrimg" not in qr_data:
                self._status.setText("生成二维码失败")
                self._status.setStyleSheet("color: #E81123;")
                return
            import base64
            qrimg = qr_data["qrimg"]
            # Strip data URI prefix: "data:image/png;base64,..."
            if qrimg.startswith("data:"):
                qrimg = qrimg.split(",", 1)[-1]
            img_data = base64.b64decode(qrimg)
            pixmap = QPixmap()
            if not pixmap.loadFromData(img_data):
                self._status.setText("二维码解码失败")
                self._status.setStyleSheet("color: #E81123;")
                return
            self._qr_label.setPixmap(pixmap.scaled(
                200, 200, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
            self._status.setText("📱 请使用网易云音乐APP扫描二维码")
            self._status.setStyleSheet("color: #107C10;")
            # Also show clickable URL as fallback
            qrurl = qr_data.get("qrurl", "")
            if qrurl:
                self._url_label = QLabel(f'<a href="{qrurl}" style="color: #4A90D9;">在浏览器中打开扫码页面</a>')
                self._url_label.setOpenExternalLinks(True)
                self._url_label.setFont(QFont("Microsoft YaHei", 9))
                self._url_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.layout().insertWidget(4, self._url_label)
            self._poll_count = 0
            self._poll_timer = QTimer(self)
            self._poll_timer.timeout.connect(self._poll_status)
            self._poll_timer.start(500)
        except Exception as e:
            self._status.setText(f"生成二维码失败: {e}")
            self._status.setStyleSheet("color: #E81123;")

    def _poll_status(self):
        if not self._key:
            return
        self._poll_count += 1
        dots = "." * (self._poll_count % 4)
        try:
            resp = self._backend.check_qr(self._key)
            if not resp:
                return
            code = resp.get("code")
            msg = resp.get("message", "")
            if code == 803:
                cookie = resp.get("cookie", "")
                if not cookie:
                    self._status.setText("⚠ 登录失败：未获取到凭证，请重试")
                    self._status.setStyleSheet("color: #E81123;")
                    self._poll_timer.stop()
                    return
                self._backend.set_cookie(cookie)
                self._status.setText("✅ 登录成功！正在验证...")
                self._status.setStyleSheet("color: #107C10; font-weight: bold;")
                self._poll_timer.stop()
                QTimer.singleShot(300, self._verify_and_accept)
            elif code == 802:
                self._status.setText(f"📱 {msg or '已扫描，请在手机上确认登录...'}{dots}")
                self._status.setStyleSheet("color: #FF8C00;")
            elif code == 801:
                self._status.setText(f"📱 {msg or '请使用网易云音乐APP扫描二维码'}{dots}")
            elif code == 800:
                self._status.setText(f"⚠ {msg or '二维码已过期'}")
                self._status.setStyleSheet("color: #E81123;")
                self._poll_timer.stop()
            else:
                self._status.setText(f"⚠ {msg or '状态异常'}(code={code})")
                self._status.setStyleSheet("color: #E81123;")
                self._poll_timer.stop()
        except Exception as e:
            self._status.setText(f"检查状态失败: {e}")

    def _verify_and_accept(self):
        """Verify login cookie is valid before accepting the dialog."""
        try:
            status = self._backend.get_login_status()
            if status and status.get("account"):
                acct = status["account"]
                user_name = acct.get("userName", "") or str(status.get("profile", {}).get("nickname", ""))
                self._status.setText(f"✅ 登录成功！欢迎 {user_name or ''}")
            elif status and status.get("profile"):
                self._status.setText(f"✅ 登录成功！欢迎 {status['profile'].get('nickname', '')}")
            else:
                self._status.setText("✅ 登录成功")
        except Exception:
            self._status.setText("✅ 登录成功")
        QTimer.singleShot(500, self.accept)

    def reject(self):
        if hasattr(self, '_poll_timer') and self._poll_timer:
            self._poll_timer.stop()
        super().reject()
