"""Settings dialog with tabbed interface and theme picker."""

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette, QIcon
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QProgressBar, QPushButton, QSlider, QTabWidget,
    QVBoxLayout, QWidget, QGridLayout, QButtonGroup, QScrollArea,
)


THEME_PREVIEWS = {
    "t1_vintage": {"name": "复古黑胶", "desc": "暖奶油 · 怀旧胶片",
                   "colors": ["#3A2A1A", "#C67B5C", "#F5E6C8"]},
    "t2_aurora": {"name": "极光梦境", "desc": "星空 · 流动极光",
                  "colors": ["#0A0E1A", "#4A5090", "#6A70C0"]},
    "t3_stone": {"name": "石灰岩", "desc": "陶土 · 温暖手工",
                 "colors": ["#4A3528", "#C67B5C", "#F5F0E8"]},
    "t4_studio": {"name": "午夜工作室", "desc": "专业 · 录音棚",
                  "colors": ["#0D0D14", "#1A0F30", "#7C3AED"]},
    "t5_neon": {"name": "霓虹脉动", "desc": "合成波 · 赛博",
                "colors": ["#050510", "#FF0080", "#00E5FF"]},
    "t6_paper": {"name": "纸墨书香", "desc": "Kindle · 零干扰",
                 "colors": ["#FDFBF7", "#E0E0E0", "#1A1A1A"]},
    "t7_spotify": {"name": "Spotify 暗色", "desc": "暗黑 · 极简律动",
                   "colors": ["#121212", "#1DB954", "#1ED760"]},
}


class SettingsDialog(QDialog):
    """Redesigned settings with Appearance / Audio / API tabs."""

    def __init__(self, config, first_run=False, parent=None):
        super().__init__(parent)
        self._config = dict(config)
        self._first_run = first_run
        self._mic_testing = False
        self._current_theme = config.get("theme", "t1_vintage")

        self.setWindowTitle("设置 — Voice Chat")
        self.setMinimumSize(540, 520)
        self.setModal(True)
        self.setObjectName("settingsDialog")
        self._setup_ui()
        self._load_values()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        header = QHBoxLayout()
        header.setContentsMargins(20, 16, 20, 12)
        title = QLabel("设置")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        header.addWidget(title)
        header.addStretch()
        self._header_close = QPushButton("✕")
        self._header_close.setFixedSize(28, 28)
        self._header_close.setFont(QFont("Segoe UI Emoji", 12))
        self._header_close.clicked.connect(self.reject)
        header.addWidget(self._header_close)
        layout.addLayout(header)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("QFrame { background: rgba(128,128,128,0.15); max-height: 1px; }")
        layout.addWidget(sep)

        # Tabs
        self._tabs = QTabWidget()
        self._tabs.setFont(QFont("Microsoft YaHei", 11))
        self._tabs.addTab(self._appearance_tab(), "🎨 外观")
        self._tabs.addTab(self._audio_tab(), "🎤 音频")
        self._tabs.addTab(self._api_tab(), "🤖 API")
        layout.addWidget(self._tabs)

        # Footer
        foot_sep = QFrame()
        foot_sep.setFrameShape(QFrame.Shape.HLine)
        foot_sep.setStyleSheet("QFrame { background: rgba(128,128,128,0.15); max-height: 1px; }")
        layout.addWidget(foot_sep)

        footer = QHBoxLayout()
        footer.setContentsMargins(20, 12, 20, 16)
        footer.addStretch()
        cancel = QPushButton("取消")
        cancel.setFont(QFont("Microsoft YaHei", 11))
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        save = QPushButton("保存设置")
        save.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        save.setObjectName("sendBtn")
        save.setDefault(True)
        save.clicked.connect(self._on_save)
        footer.addWidget(save)
        layout.addLayout(footer)

    def _appearance_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        label = QLabel("选择你喜欢的界面主题")
        label.setFont(QFont("Microsoft YaHei", 10))
        layout.addWidget(label)

        # Theme grid
        self._theme_cards = {}
        grid = QGridLayout()
        grid.setSpacing(8)
        for i, (key, info) in enumerate(THEME_PREVIEWS.items()):
            card = self._make_theme_card(key, info)
            row, col = divmod(i, 3)
            grid.addWidget(card, row, col)
            self._theme_cards[key] = card
        layout.addLayout(grid)

        layout.addStretch()
        return w

    def _make_theme_card(self, key, info):
        card = QPushButton()
        card.setObjectName("themeCard")
        card.setFixedSize(150, 90)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setCheckable(True)
        card.setProperty("theme_key", key)
        card.clicked.connect(lambda: self._select_theme(key))

        inner = QVBoxLayout(card)
        inner.setContentsMargins(10, 10, 10, 8)
        inner.setSpacing(6)

        # Color preview bar
        preview = QWidget()
        preview.setFixedHeight(24)
        preview_layout = QHBoxLayout(preview)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.setSpacing(0)
        for color in info["colors"]:
            swatch = QWidget()
            swatch.setStyleSheet(f"background: {color};")
            preview_layout.addWidget(swatch)
        inner.addWidget(preview)

        name = QLabel(info["name"])
        name.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        inner.addWidget(name)

        desc = QLabel(info["desc"])
        desc.setFont(QFont("Microsoft YaHei", 8))
        desc.setStyleSheet("color: rgba(128,128,128,0.8);")
        inner.addWidget(desc)

        inner.addStretch()
        return card

    def _select_theme(self, key):
        self._current_theme = key
        for k, card in self._theme_cards.items():
            card.setChecked(k == key)

    def _audio_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(14)

        # --- Mic section ---
        sec_label = QLabel("语音输入")
        sec_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        sec_label.setStyleSheet("color: rgba(128,128,128,0.7); text-transform: uppercase; letter-spacing: 1px;")
        layout.addWidget(sec_label)

        # Mic device
        mic_row = QHBoxLayout()
        mic_row.addWidget(QLabel("麦克风"))
        self._mic_combo = QComboBox()
        self._populate_mics()
        mic_row.addWidget(self._mic_combo, 1)
        layout.addLayout(mic_row)

        # Mic test
        test_row = QHBoxLayout()
        self._mic_test_btn = QPushButton("测试麦克风")
        self._mic_test_btn.setFont(QFont("Microsoft YaHei", 10))
        self._mic_test_btn.setCheckable(True)
        self._mic_test_btn.toggled.connect(self._on_mic_test)
        test_row.addWidget(self._mic_test_btn)
        self._mic_bar = QProgressBar()
        self._mic_bar.setRange(0, 100)
        self._mic_bar.setValue(0)
        self._mic_bar.setMaximumHeight(8)
        self._mic_bar.setTextVisible(False)
        test_row.addWidget(self._mic_bar, 1)
        layout.addLayout(test_row)

        # Mic gain
        gain_row = QHBoxLayout()
        gain_row.addWidget(QLabel("麦克风增益"))
        self._gain_slider = QSlider(Qt.Orientation.Horizontal)
        self._gain_slider.setRange(50, 300)
        self._gain_slider.setValue(100)
        gain_row.addWidget(self._gain_slider, 1)
        self._gain_label = QLabel("100%")
        self._gain_label.setFixedWidth(40)
        self._gain_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._gain_slider.valueChanged.connect(lambda v: self._gain_label.setText(f"{v}%"))
        gain_row.addWidget(self._gain_label)
        layout.addLayout(gain_row)

        # --- Output section ---
        out_label = QLabel("语音输出")
        out_label.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
        out_label.setStyleSheet("color: rgba(128,128,128,0.7); text-transform: uppercase; letter-spacing: 1px; margin-top: 4px;")
        layout.addWidget(out_label)

        # TTS voice
        voice_row = QHBoxLayout()
        voice_row.addWidget(QLabel("TTS 语音"))
        self._voice_combo = QComboBox()
        self._voice_combo.addItem("晓晓 (中文女声)", "zh-CN-XiaoxiaoNeural")
        self._voice_combo.addItem("云希 (中文男声)", "zh-CN-YunxiNeural")
        self._voice_combo.addItem("晓伊 (中文女声)", "zh-CN-XiaoyiNeural")
        self._voice_combo.addItem("云扬 (中文男声)", "zh-CN-YunyangNeural")
        self._voice_combo.addItem("Jenny (English Female)", "en-US-JennyNeural")
        voice_row.addWidget(self._voice_combo, 1)
        layout.addLayout(voice_row)

        # Volume
        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel("输出音量"))
        self._vol_slider = QSlider(Qt.Orientation.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(80)
        vol_row.addWidget(self._vol_slider, 1)
        self._vol_label = QLabel("80%")
        self._vol_label.setFixedWidth(40)
        self._vol_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._vol_slider.valueChanged.connect(lambda v: self._vol_label.setText(f"{v}%"))
        vol_row.addWidget(self._vol_label)
        layout.addLayout(vol_row)

        # Rate
        rate_row = QHBoxLayout()
        rate_row.addWidget(QLabel("语速"))
        self._rate_slider = QSlider(Qt.Orientation.Horizontal)
        self._rate_slider.setRange(-50, 100)
        self._rate_slider.setValue(10)
        rate_row.addWidget(self._rate_slider, 1)
        self._rate_label = QLabel("+10%")
        self._rate_label.setFixedWidth(40)
        self._rate_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._rate_slider.valueChanged.connect(lambda v: self._rate_label.setText(f"{v:+d}%"))
        rate_row.addWidget(self._rate_label)
        layout.addLayout(rate_row)

        layout.addStretch()
        return w

    def _api_tab(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        provider_row = QHBoxLayout()
        provider_row.addWidget(QLabel("提供商"))
        self._provider_combo = QComboBox()
        self._provider_combo.addItem("DeepSeek (推荐)", "deepseek")
        self._provider_combo.addItem("Anthropic Claude", "anthropic")
        self._provider_combo.addItem("OpenAI", "openai")
        provider_row.addWidget(self._provider_combo, 1)
        layout.addLayout(provider_row)

        model_row = QHBoxLayout()
        model_row.addWidget(QLabel("模型"))
        self._model_input = QLineEdit()
        self._model_input.setPlaceholderText("默认: deepseek-v4-pro")
        model_row.addWidget(self._model_input, 1)
        layout.addLayout(model_row)

        layout.addWidget(QLabel("API Key"))
        key_layout = QHBoxLayout()
        self._key_input = QLineEdit()
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._key_input.setPlaceholderText("输入 API Key...")
        self._key_input.setFont(QFont("Consolas", 10))
        key_layout.addWidget(self._key_input, 1)
        self._show_key = QPushButton("显示")
        self._show_key.setFont(QFont("Microsoft YaHei", 9))
        self._show_key.clicked.connect(self._toggle_key_visibility)
        key_layout.addWidget(self._show_key)
        layout.addLayout(key_layout)

        layout.addStretch()
        return w

    def _toggle_key_visibility(self):
        if self._key_input.echoMode() == QLineEdit.EchoMode.Password:
            self._key_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self._show_key.setText("隐藏")
        else:
            self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
            self._show_key.setText("显示")

    def _populate_mics(self):
        try:
            import sounddevice as sd
            for i, dev in enumerate(sd.query_devices()):
                if dev["max_input_channels"] > 0:
                    label = f"[{i}] {dev['name']}"
                    self._mic_combo.addItem(label, i)
        except Exception:
            self._mic_combo.addItem("默认设备", -1)

    def _on_mic_test(self, checked):
        if checked:
            self._start_mic_test()
        else:
            self._stop_mic_test()

    def _start_mic_test(self):
        import sounddevice as sd
        import numpy as np
        self._mic_testing = True
        self._mic_test_btn.setText("停止测试")
        self._test_device = self._mic_combo.currentData()

        def callback(indata, _frames, _time, _status):
            if not self._mic_testing:
                raise sd.CallbackStop()
            level = float(np.sqrt(np.mean(indata.astype(np.float64) ** 2)))
            pct = min(int(level / 0.05 * 100), 100)
            self._mic_bar.setValue(pct)

        try:
            self._test_stream = sd.InputStream(
                samplerate=16000, channels=1, dtype="float32",
                device=self._test_device if self._test_device and self._test_device >= 0 else None,
                callback=callback, blocksize=480,
            )
            self._test_stream.start()
        except Exception:
            self._mic_bar.setValue(0)
            self._mic_test_btn.setChecked(False)
            self._mic_test_btn.setText("测试失败")

    def _stop_mic_test(self):
        self._mic_testing = False
        self._mic_test_btn.setText("测试麦克风")
        if hasattr(self, "_test_stream"):
            try:
                self._test_stream.stop()
                self._test_stream.close()
            except Exception:
                pass
        self._mic_bar.setValue(0)

    def _load_values(self):
        # API
        self._provider_combo.setCurrentIndex(
            max(0, self._provider_combo.findData(self._config.get("provider", "deepseek"))))
        self._key_input.setText(self._config.get("api_key", ""))
        self._model_input.setText(self._config.get("model", ""))

        # Audio
        mic = self._config.get("device", -1)
        idx = self._mic_combo.findData(mic)
        if idx >= 0:
            self._mic_combo.setCurrentIndex(idx)

        voice = self._config.get("voice", "zh-CN-XiaoxiaoNeural")
        idx = self._voice_combo.findData(voice)
        if idx >= 0:
            self._voice_combo.setCurrentIndex(idx)

        try:
            self._rate_slider.setValue(int(self._config.get("rate", "+10%").replace("%", "").replace("+", "")))
        except ValueError:
            self._rate_slider.setValue(10)

        self._vol_slider.setValue(self._config.get("volume", 80))
        self._gain_slider.setValue(self._config.get("mic_gain", 100))

        # Theme
        self._current_theme = self._config.get("theme", "t1_vintage")
        if self._current_theme in self._theme_cards:
            self._theme_cards[self._current_theme].setChecked(True)

    def _on_save(self):
        api_key = self._key_input.text().strip()
        if not api_key and not self._first_run:
            pass  # Don't require re-entering key if already set

        self._stop_mic_test()

        if api_key:
            self._config["api_key"] = api_key
        self._config["provider"] = self._provider_combo.currentData()
        self._config["model"] = self._model_input.text().strip()
        self._config["device"] = self._mic_combo.currentData()
        self._config["voice"] = self._voice_combo.currentData()
        self._config["rate"] = f"{self._rate_slider.value():+d}%"
        self._config["volume"] = self._vol_slider.value()
        self._config["mic_gain"] = self._gain_slider.value()
        self._config["theme"] = self._current_theme
        self.accept()

    def get_config(self):
        return dict(self._config)
