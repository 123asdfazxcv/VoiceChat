"""Theme system for Voice Chat — 6 built-in themes with QSS stylesheets.

Theme names:
    t1_vintage   — 复古黑胶 (Warm cream + dark brown, film grain feel)
    t2_aurora    — 极光梦境 (Deep blue-purple + cyan, starry dreamy)
    t3_stone     — 石灰岩 (Terracotta + sand, organic warm)
    t4_studio    — 午夜工作室 (Dark purple + waveform green, professional)
    t5_neon      — 霓虹脉动 (Neon pink + cyan, cyberpunk)
    t6_paper     — 纸墨书香 (Paper white + ink black, Kindle-like)

Each theme provides:
    - QSS stylesheet string for the entire app
    - Color constants for use in widget code
    - Per-theme custom styling for specific components
"""

THEMES = {
    "t1_vintage": {
        "name": "复古黑胶",
        "desc": "暖奶油 · 怀旧胶片",
        "colors": {
            "bg": "#FFFBEB",
            "bg_dark": "#451A03",
            "bg_chat": "#FFFBEB",
            "fg": "#451A03",
            "fg_light": "#FFFBEB",
            "accent": "#C2410C",
            "accent_hover": "#D97706",
            "border": "#FDE9D1",
            "border_light": "#FDE0C8",
            "muted": "#9A7B5C",
            "bubble_assistant": "#FEF3C7",
            "bubble_user": "#C2410C",
            "bubble_user_fg": "#FFFFFF",
            "input_bg": "#FFFFFF",
            "input_border": "#FDE0C8",
            "btn_primary": "#451A03",
            "btn_primary_fg": "#FFFBEB",
            "status_dot": "#DC2626",
            "danger": "#DC2626",
        },
        "qss": """
            /* === MAIN WINDOW === */
            QMainWindow { background: #F5E6C8; color: #451A03; }

            /* === MUSIC PANEL === */
            #musicPanel {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #451A03, stop:1 #2A1A10);
                color: #F5E6C8;
                border-right: 2px solid #C67B5C;
            }

            /* === CHAT AREA === */
            #chatPanel { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #FDF8F0, stop:1 #F5E6C8); }
            #chatHeader { color: #451A03; font-weight: bold; font-size: 13px; padding: 8px 12px; }

            /* === STATUS BAR === */
            #statusBar { color: #8A7A6A; font-size: 11px; }

            /* === INPUT & BUTTONS === */
            QLineEdit {
                padding: 10px 14px; border: 1px solid #DDD; border-radius: 8px;
                background: #FFF; color: #451A03; font-size: 13px;
            }
            QLineEdit:focus { border-color: #C67B5C; }

            QPushButton {
                padding: 8px 16px; border: 1px solid #D8C8B0; border-radius: 6px;
                background: transparent; color: #8A7A6A; font-size: 12px;
                font-family: "Microsoft YaHei";
            }
            QPushButton:hover { background: rgba(0,0,0,0.05); color: #451A03; }

            QPushButton#sendBtn {
                background: #451A03; color: #F5E6C8; border: none; font-weight: bold;
                padding: 10px 20px; border-radius: 8px;
            }
            QPushButton#sendBtn:hover { background: #4A3A2A; }

            QPushButton#micToggle {
                border: 1px solid #D8C8B0; border-radius: 6px; padding: 6px 14px;
            }
            QPushButton#micToggle:checked { background: #666; color: white; border-color: #666; }

            /* === SCROLLBAR === */
            QScrollBar:vertical {
                background: transparent; width: 6px; border: none;
            }
            QScrollBar::handle:vertical {
                background: rgba(0,0,0,0.15); border-radius: 3px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

            /* === SLIDER === */
            QSlider::groove:horizontal {
                height: 4px; background: #E8D5B0; border-radius: 2px;
            }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #FDF8F0; border: 2px solid #C67B5C; border-radius: 7px;
            }

            /* === COMBOBOX === */
            QComboBox {
                padding: 8px 12px; border: 1px solid #E0D5C0; border-radius: 6px;
                background: #FFF; color: #451A03; font-size: 12px;
            }
            QComboBox:hover { border-color: #C67B5C; }
            QComboBox QAbstractItemView {
                background: #FFF; color: #451A03; border: 1px solid #E0D5C0;
                selection-background-color: #E8D5B0;
            }

            /* === PROGRESS BAR === */
            QProgressBar {
                border: none; background: #E8E8E8; border-radius: 4px; text-align: center;
            }
            QProgressBar::chunk { background: #C67B5C; border-radius: 4px; }

            /* === SETTINGS DIALOG === */
            #settingsDialog {
                background: #FDF8F0; color: #451A03;
                border: 1px solid #E8D5B0; border-radius: 16px;
            }
            #settingsHeader { border-bottom: 1px solid #E8D5B0; padding: 14px 18px; font-weight: bold; }
            #themeCard {
                background: #FFF; border: 2px solid #E8DDD0; border-radius: 10px; padding: 12px;
            }
            #themeCard:hover { border-color: #C67B5C; }
            #themeCard[active="true"] { border-color: #C67B5C; }

            /* === LABELS === */
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }

            /* === MUSIC PANEL - TOP === */
            #musicTop {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #451A03, stop:1 #2A1A10);
            }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #F5E6C8; }
            QLabel#trackArtist { font-size: 11px; color: rgba(245,230,200,0.55); }
            QLabel#lyricLine {
                font-size: 11px; color: rgba(245,230,200,0.45); padding: 0 20px;
            }

            QLabel#albumCover {
                border-radius: 50px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #2D1B69, stop:1 #1A1040);
                border: 3px solid rgba(245,230,200,0.15);
            }
            QLabel#timeLabel { font-size: 10px; color: rgba(245,230,200,0.4); }
            /* === INFO BUTTONS (in cover row) === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 12px;
                border: 1px solid rgba(245,230,200,0.12);
                background: rgba(245,230,200,0.06); color: rgba(245,230,200,0.55);
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: rgba(245,230,200,0.12); color: #F5E6C8; }

            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: rgba(245,230,200,0.1); border-radius: 2px;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #F5E6C8; border: 2px solid #C67B5C; border-radius: 6px;
            }

            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid rgba(245,230,200,0.12); border-radius: 8px;
                background: rgba(245,230,200,0.06); color: rgba(245,230,200,0.55);
            }
            QPushButton#miniBtn:hover { background: rgba(245,230,200,0.12); color: #F5E6C8; }

            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: rgba(245,230,200,0.1); border-radius: 2px;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #F5E6C8; border: 2px solid #C67B5C; border-radius: 7px;
            }

            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 20px; border: 1px solid rgba(58,42,26,0.15);
                background: rgba(58,42,26,0.04); color: #451A03;
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: rgba(58,42,26,0.1); }

            QPushButton#playBtn {
                border-radius: 28px; border: none;
                background: #C67B5C; color: #FFF;
                font-size: 18px;
            }
            QPushButton#playBtn:hover { background: #D4956B; }

            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }

            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #F5E6C8; }

            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid rgba(58,42,26,0.1);
                border-radius: 20px; background: rgba(58,42,26,0.04);
                color: #451A03; font-size: 12px;
            }
            QLineEdit#searchInput:focus { border-color: #C67B5C; }
            QLineEdit#searchInput::placeholder { color: rgba(58,42,26,0.25); }

            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 8px;
                background: transparent; color: rgba(58,42,26,0.4);
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: rgba(58,42,26,0.7); background: rgba(0,0,0,0.03); }
            QPushButton#tabBtn:checked { color: #451A03; background: rgba(198,123,92,0.12); }

            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: rgba(58,42,26,0.7); font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 6px; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: rgba(0,0,0,0.04); color: #451A03; }
            QListWidget#songList::item:selected { background: rgba(198,123,92,0.15); color: #451A03; }
        """,
    },

    "t2_aurora": {
        "name": "极光梦境",
        "desc": "星空 · 流动极光",
        "colors": {
            "bg": "#0A0E1A",
            "bg_dark": "#0D1230",
            "bg_chat": "#0A0E1A",
            "fg": "#D0D8F0",
            "fg_light": "#C0C8E0",
            "accent": "#6A70C0",
            "accent_hover": "#8A90E0",
            "border": "rgba(255,255,255,0.06)",
            "border_light": "rgba(255,255,255,0.04)",
            "muted": "#667788",
            "bubble_assistant": "rgba(255,255,255,0.04)",
            "bubble_user": "rgba(100,120,220,0.25)",
            "bubble_user_fg": "#FFFFFF",
            "input_bg": "rgba(255,255,255,0.03)",
            "input_border": "rgba(255,255,255,0.08)",
            "btn_primary": "#4450A0",
            "btn_primary_fg": "#FFFFFF",
            "status_dot": "#5CE6B0",
            "danger": "#EF4444",
        },
        "qss": """
            QMainWindow { background: #0A0E1A; color: #D0D8F0; }
            #musicPanel {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 rgba(15,18,40,0.95), stop:1 rgba(10,12,30,0.98));
                color: #D0D8F0; border-right: 1px solid rgba(120,120,255,0.12);
            }
            #chatPanel { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0A0E1A, stop:1 #0D1230); }
            #chatHeader { color: #C0C8E0; font-weight: bold; font-size: 13px; padding: 8px 12px; }
            #statusBar { color: #667; font-size: 11px; }
            QLineEdit {
                padding: 10px 14px; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;
                background: rgba(255,255,255,0.03); color: #DDD; font-size: 13px;
            }
            QLineEdit:focus { border-color: #6A70C0; }
            QPushButton {
                padding: 8px 16px; border: 1px solid rgba(255,255,255,0.06); border-radius: 6px;
                background: transparent; color: #667; font-size: 12px;
            }
            QPushButton:hover { background: rgba(255,255,255,0.06); color: #BBB; }
            QPushButton#sendBtn {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #4450A0, stop:1 #6050A0);
                color: #FFF; border: none; font-weight: bold; padding: 10px 20px; border-radius: 8px;
            }
            QPushButton#sendBtn:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #5560B0, stop:1 #7060B0); }
            QPushButton#micToggle { border: 1px solid rgba(255,255,255,0.06); }
            QPushButton#micToggle:checked { background: #666; color: white; }
            QScrollBar:vertical { background: transparent; width: 6px; }
            QScrollBar::handle:vertical { background: rgba(255,255,255,0.08); border-radius: 3px; min-height: 30px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QSlider::groove:horizontal { height: 4px; background: rgba(255,255,255,0.06); border-radius: 2px; }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #1A1E40; border: 2px solid #6A70C0; border-radius: 7px;
            }
            QComboBox {
                padding: 8px 12px; border: 1px solid rgba(255,255,255,0.08); border-radius: 6px;
                background: rgba(255,255,255,0.03); color: #DDD; font-size: 12px;
            }
            QComboBox QAbstractItemView {
                background: #0D1230; color: #DDD; border: 1px solid rgba(255,255,255,0.08);
                selection-background-color: rgba(100,120,220,0.2);
            }
            QProgressBar { border: none; background: rgba(255,255,255,0.04); border-radius: 4px; }
            QProgressBar::chunk { background: #6A70C0; border-radius: 4px; }
            #settingsDialog { background: #0D1230; color: #D0D8F0; border: 1px solid rgba(255,255,255,0.06); border-radius: 16px; }
            #settingsHeader { border-bottom: 1px solid rgba(255,255,255,0.06); padding: 14px 18px; font-weight: bold; }
            #themeCard {
                background: rgba(255,255,255,0.03); border: 2px solid rgba(255,255,255,0.06);
                border-radius: 10px; padding: 12px;
            }
            #themeCard:hover { border-color: #6A70C0; }
            #themeCard[active="true"] { border-color: #6A70C0; }
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #D0D8F0; }

            /* === MUSIC PANEL - TOP === */
            #musicTop {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 rgba(15,18,40,0.95), stop:1 rgba(10,12,30,0.98));
            }
            QLabel#trackArtist { font-size: 11px; color: rgba(200,210,240,0.45); }
            QLabel#lyricLine { font-size: 11px; color: rgba(160,180,230,0.35); padding: 0 20px; }
            QLabel#timeLabel { font-size: 10px; color: rgba(200,210,240,0.3); }
            QLabel#albumCover {
                border-radius: 70px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #1A1E50, stop:1 #0D1230);
                border: 3px solid rgba(106,112,192,0.2);
            }
            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: rgba(106,112,192,0.1); border-radius: 2px;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #D0D8F0; border: 2px solid #6A70C0; border-radius: 6px;
            }
            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid rgba(106,112,192,0.1); border-radius: 8px;
                background: rgba(106,112,192,0.06); color: rgba(200,210,240,0.45);
            }
            QPushButton#miniBtn:hover { background: rgba(106,112,192,0.15); color: #D0D8F0; }
            /* === INFO BUTTONS === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 12px;
                border: 1px solid rgba(106,112,192,0.1);
                background: rgba(106,112,192,0.06); color: rgba(200,210,240,0.45);
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: rgba(106,112,192,0.15); color: #D0D8F0; }
            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: rgba(106,112,192,0.1); border-radius: 2px;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #151838; border: 2px solid #6A70C0; border-radius: 7px;
            }
            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 20px; border: 1px solid rgba(106,112,192,0.12);
                background: rgba(106,112,192,0.05); color: rgba(200,210,240,0.55);
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: rgba(106,112,192,0.15); color: #D0D8F0; }
            QPushButton#playBtn {
                border-radius: 28px; border: none;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #6A70C0, stop:1 #5070C0);
                color: #FFF; font-size: 18px;
            }
            QPushButton#playBtn:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #7A80D0, stop:1 #6080D0); }
            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }
            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #0A0E1A; }
            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid rgba(106,112,192,0.1);
                border-radius: 20px; background: rgba(106,112,192,0.05);
                color: #D0D8F0; font-size: 12px;
            }
            QLineEdit#searchInput:focus { border-color: #6A70C0; }
            QLineEdit#searchInput::placeholder { color: rgba(208,216,240,0.2); }
            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 8px;
                background: transparent; color: rgba(208,216,240,0.3);
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: rgba(208,216,240,0.6); background: rgba(106,112,192,0.06); }
            QPushButton#tabBtn:checked { color: #D0D8F0; background: rgba(106,112,192,0.15); }
            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: rgba(208,216,240,0.55); font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 6px; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: rgba(106,112,192,0.08); color: #D0D8F0; }
            QListWidget#songList::item:selected { background: rgba(106,112,192,0.18); color: #D0D8F0; }
        """,
    },

    "t3_stone": {
        "name": "石灰岩",
        "desc": "陶土 · 温暖手工",
        "colors": {
            "bg": "#F5F0E8", "bg_dark": "#4A3528", "bg_chat": "#FDFAF6",
            "fg": "#4A3528", "fg_light": "#F0E8DD",
            "accent": "#C67B5C", "accent_hover": "#D4956B",
            "border": "#E8DDD0", "border_light": "#D8C8B8",
            "muted": "#8A7A6A",
            "bubble_assistant": "#E8DDD0", "bubble_user": "#B5651D",
            "bubble_user_fg": "#FFFFFF",
            "input_bg": "#FFFFFF", "input_border": "#E0D5C8",
            "btn_primary": "#4A3528", "btn_primary_fg": "#F5F0E8",
            "status_dot": "#C67B5C", "danger": "#DC2626",
        },
        "qss": """
            QMainWindow { background: #F5F0E8; color: #4A3528; }
            #musicPanel {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #4A3528, stop:1 #3A2820);
                color: #F0E8DD; border-right: 2px solid #C67B5C;
            }
            #chatPanel { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #FDFAF6, stop:1 #F5F0E8); }
            #chatHeader { color: #4A3528; font-weight: bold; font-size: 13px; padding: 8px 12px; }
            QLineEdit {
                padding: 10px 14px; border: 1px solid #E0D5C8; border-radius: 8px;
                background: #FFF; color: #4A3528; font-size: 13px;
            }
            QLineEdit:focus { border-color: #C67B5C; }
            QPushButton {
                padding: 8px 16px; border: 1px solid #D8C8B8; border-radius: 6px;
                background: transparent; color: #8A7A6A; font-size: 12px;
            }
            QPushButton:hover { background: rgba(0,0,0,0.04); color: #4A3528; }
            QPushButton#sendBtn { background: #4A3528; color: #F5F0E8; border: none; font-weight: bold; }
            QPushButton#sendBtn:hover { background: #5A4538; }
            QPushButton#micToggle:checked { background: #666; color: white; }
            QScrollBar:vertical { background: transparent; width: 6px; }
            QScrollBar::handle:vertical { background: rgba(0,0,0,0.10); border-radius: 3px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QSlider::groove:horizontal { height: 4px; background: #E8DDD0; border-radius: 2px; }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #FDFAF6; border: 2px solid #C67B5C; border-radius: 7px;
            }
            QComboBox {
                padding: 8px 12px; border: 1px solid #E0D5C0; border-radius: 6px;
                background: #FFF; color: #4A3528; font-size: 12px;
            }
            QComboBox QAbstractItemView {
                background: #FFF; color: #4A3528; border: 1px solid #E0D5C0;
                selection-background-color: #E8DDD0;
            }
            QProgressBar { border: none; background: #E8E4DC; border-radius: 4px; }
            QProgressBar::chunk { background: #C67B5C; border-radius: 4px; }
            #settingsDialog { background: #FDFAF6; color: #4A3528; border: 1px solid #E8DDD0; border-radius: 16px; }
            #settingsHeader { border-bottom: 1px solid #E8DDD0; }
            #themeCard { background: #FFF; border: 2px solid #E8DDD0; border-radius: 10px; padding: 12px; }
            #themeCard:hover { border-color: #C67B5C; }
            #themeCard[active="true"] { border-color: #B5651D; }
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #F0E8DD; }

            /* === MUSIC PANEL - TOP === */
            #musicTop {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #4A3528, stop:1 #3A2820);
            }
            QLabel#trackArtist { font-size: 11px; color: rgba(240,232,221,0.5); }
            QLabel#lyricLine { font-size: 11px; color: rgba(240,232,221,0.35); padding: 0 20px; }
            QLabel#timeLabel { font-size: 10px; color: rgba(240,232,221,0.3); }
            QLabel#albumCover {
                border-radius: 70px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #5A4538, stop:1 #3A2820);
                border: 3px solid rgba(198,123,92,0.25);
            }
            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: rgba(240,232,221,0.1); border-radius: 2px;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #FDFAF6; border: 2px solid #C67B5C; border-radius: 6px;
            }
            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid rgba(198,123,92,0.1); border-radius: 8px;
                background: rgba(198,123,92,0.05); color: rgba(240,232,221,0.5);
            }
            QPushButton#miniBtn:hover { background: rgba(198,123,92,0.15); color: #F0E8DD; }
            /* === INFO BUTTONS === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 12px;
                border: 1px solid rgba(198,123,92,0.1);
                background: rgba(198,123,92,0.05); color: rgba(240,232,221,0.5);
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: rgba(198,123,92,0.15); color: #F0E8DD; }
            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: rgba(240,232,221,0.1); border-radius: 2px;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #FDFAF6; border: 2px solid #C67B5C; border-radius: 7px;
            }
            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 20px; border: 1px solid rgba(74,53,40,0.12);
                background: rgba(74,53,40,0.04); color: #4A3528;
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: rgba(74,53,40,0.1); color: #2A1A10; }
            QPushButton#playBtn {
                border-radius: 28px; border: none;
                background: #C67B5C; color: #FFF;
                font-size: 18px;
            }
            QPushButton#playBtn:hover { background: #D4956B; }
            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }
            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #F5F0E8; }
            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid rgba(74,53,40,0.1);
                border-radius: 20px; background: rgba(74,53,40,0.04);
                color: #4A3528; font-size: 12px;
            }
            QLineEdit#searchInput:focus { border-color: #C67B5C; }
            QLineEdit#searchInput::placeholder { color: rgba(74,53,40,0.25); }
            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 8px;
                background: transparent; color: rgba(74,53,40,0.35);
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: rgba(74,53,40,0.65); background: rgba(0,0,0,0.03); }
            QPushButton#tabBtn:checked { color: #4A3528; background: rgba(198,123,92,0.12); }
            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: rgba(74,53,40,0.6); font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 6px; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: rgba(0,0,0,0.04); color: #4A3528; }
            QListWidget#songList::item:selected { background: rgba(198,123,92,0.15); color: #4A3528; }
        """,
    },

    "t4_studio": {
        "name": "午夜工作室",
        "desc": "专业 · 录音棚",
        "colors": {
            "bg": "#0D0D14", "bg_dark": "#0F0A20", "bg_chat": "#0D0D14",
            "fg": "#D0C8F0", "fg_light": "#C0B8E8",
            "accent": "#7C3AED", "accent_hover": "#9B6CF6",
            "border": "rgba(124,58,237,0.08)", "border_light": "rgba(124,58,237,0.04)",
            "muted": "#706890",
            "bubble_assistant": "rgba(255,255,255,0.03)", "bubble_user": "rgba(124,58,237,0.25)",
            "bubble_user_fg": "#FFFFFF",
            "input_bg": "rgba(255,255,255,0.03)", "input_border": "rgba(124,58,237,0.06)",
            "btn_primary": "#7C3AED", "btn_primary_fg": "#FFFFFF",
            "status_dot": "#22C55E", "danger": "#EF4444",
        },
        "qss": """
            QMainWindow { background: #0D0D14; color: #D0C8F0; }
            #musicPanel {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0F0A20, stop:1 #080414);
                color: #D0C8F0; border-right: 1px solid rgba(124,58,237,0.12);
            }
            #chatPanel { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0D0D14, stop:1 #0F0D1A); }
            #chatHeader { color: #C4B5FD; font-weight: bold; font-size: 13px; padding: 8px 12px; }
            QLineEdit {
                padding: 10px 14px; border: 1px solid rgba(124,58,237,0.06); border-radius: 8px;
                background: rgba(255,255,255,0.03); color: #DDD; font-size: 13px;
            }
            QLineEdit:focus { border-color: #7C3AED; }
            QPushButton {
                padding: 8px 16px; border: 1px solid rgba(124,58,237,0.06); border-radius: 6px;
                background: transparent; color: #706890; font-size: 12px;
            }
            QPushButton:hover { background: rgba(124,58,237,0.06); color: #BBB; }
            QPushButton#sendBtn {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #7C3AED, stop:1 #6366F1);
                color: #FFF; border: none; font-weight: bold;
            }
            QPushButton#micToggle:checked { background: #666; color: white; }
            QScrollBar:vertical { background: transparent; width: 6px; }
            QScrollBar::handle:vertical { background: rgba(124,58,237,0.08); border-radius: 3px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QSlider::groove:horizontal { height: 4px; background: rgba(167,139,250,0.06); border-radius: 2px; }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #1A1040; border: 2px solid #7C3AED; border-radius: 7px;
            }
            QComboBox {
                padding: 8px 12px; border: 1px solid rgba(124,58,237,0.08); border-radius: 6px;
                background: rgba(255,255,255,0.02); color: #DDD; font-size: 12px;
            }
            QComboBox QAbstractItemView {
                background: #0F0D1A; color: #DDD; border: 1px solid rgba(124,58,237,0.08);
                selection-background-color: rgba(124,58,237,0.2);
            }
            QProgressBar { border: none; background: rgba(167,139,250,0.04); border-radius: 4px; }
            QProgressBar::chunk { background: #7C3AED; border-radius: 4px; }
            #settingsDialog { background: #0F0D1A; color: #D0C8F0; border: 1px solid rgba(124,58,237,0.1); border-radius: 16px; }
            #settingsHeader { border-bottom: 1px solid rgba(124,58,237,0.1); }
            #themeCard { background: rgba(255,255,255,0.02); border: 2px solid rgba(124,58,237,0.08); border-radius: 10px; padding: 12px; }
            #themeCard:hover { border-color: #7C3AED; }
            #themeCard[active="true"] { border-color: #7C3AED; }
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #D0C8F0; }

            /* === MUSIC PANEL - TOP === */
            #musicTop {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0F0A20, stop:1 #080414);
            }
            QLabel#trackArtist { font-size: 11px; color: rgba(196,181,253,0.45); }
            QLabel#lyricLine { font-size: 11px; color: rgba(167,139,250,0.35); padding: 0 20px; }
            QLabel#timeLabel { font-size: 10px; color: rgba(196,181,253,0.3); }
            QLabel#albumCover {
                border-radius: 70px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #2D1B50, stop:1 #150830);
                border: 3px solid rgba(124,58,237,0.2);
            }
            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: rgba(124,58,237,0.1); border-radius: 2px;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #D0C8F0; border: 2px solid #7C3AED; border-radius: 6px;
            }
            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid rgba(124,58,237,0.1); border-radius: 8px;
                background: rgba(124,58,237,0.06); color: rgba(196,181,253,0.45);
            }
            QPushButton#miniBtn:hover { background: rgba(124,58,237,0.15); color: #C4B5FD; }
            /* === INFO BUTTONS === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 12px;
                border: 1px solid rgba(124,58,237,0.1);
                background: rgba(124,58,237,0.06); color: rgba(196,181,253,0.45);
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: rgba(124,58,237,0.15); color: #C4B5FD; }
            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: rgba(124,58,237,0.08); border-radius: 2px;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #1A1040; border: 2px solid #7C3AED; border-radius: 7px;
            }
            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 20px; border: 1px solid rgba(124,58,237,0.12);
                background: rgba(124,58,237,0.05); color: rgba(196,181,253,0.55);
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: rgba(124,58,237,0.15); color: #B8A4F0; }
            QPushButton#playBtn {
                border-radius: 28px; border: none;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #7C3AED, stop:1 #6366F1);
                color: #FFF; font-size: 18px;
            }
            QPushButton#playBtn:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #9B6CF6, stop:1 #7378F5); }
            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }
            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #0D0D14; }
            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid rgba(124,58,237,0.1);
                border-radius: 20px; background: rgba(124,58,237,0.04);
                color: #D0C8F0; font-size: 12px;
            }
            QLineEdit#searchInput:focus { border-color: #7C3AED; }
            QLineEdit#searchInput::placeholder { color: rgba(208,200,240,0.2); }
            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 8px;
                background: transparent; color: rgba(208,200,240,0.3);
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: rgba(208,200,240,0.6); background: rgba(124,58,237,0.06); }
            QPushButton#tabBtn:checked { color: #C4B5FD; background: rgba(124,58,237,0.15); }
            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: rgba(208,200,240,0.55); font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 6px; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: rgba(124,58,237,0.08); color: #D0C8F0; }
            QListWidget#songList::item:selected { background: rgba(124,58,237,0.18); color: #D0C8F0; }
        """,
    },

    "t5_neon": {
        "name": "霓虹脉动",
        "desc": "合成波 · 赛博",
        "colors": {
            "bg": "#050510", "bg_dark": "#0A0019", "bg_chat": "#050510",
            "fg": "#E0C0FF", "fg_light": "#D0C0E0",
            "accent": "#FF0080", "accent_hover": "#FF3399",
            "border": "rgba(255,0,128,0.08)", "border_light": "rgba(255,0,128,0.04)",
            "muted": "#7050A0",
            "bubble_assistant": "rgba(20,0,40,0.5)", "bubble_user": "rgba(176,0,100,0.4)",
            "bubble_user_fg": "#FFFFFF",
            "input_bg": "rgba(20,0,40,0.3)", "input_border": "rgba(255,0,128,0.08)",
            "btn_primary": "#C00060", "btn_primary_fg": "#FFFFFF",
            "status_dot": "#00E5FF", "danger": "#EF4444",
        },
        "qss": """
            QMainWindow { background: #050510; color: #E0C0FF; }
            #musicPanel {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 rgba(10,0,25,0.95), stop:1 rgba(4,0,12,0.98));
                color: #E0C0FF; border-right: 1px solid rgba(255,0,128,0.12);
            }
            #chatPanel { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #050510, stop:1 #080518); }
            #chatHeader { color: #E0C0FF; font-weight: bold; font-size: 13px; padding: 8px 12px; }
            QLineEdit {
                padding: 10px 14px; border: 1px solid rgba(255,0,128,0.08); border-radius: 8px;
                background: rgba(20,0,40,0.3); color: #D0C8E0; font-size: 13px;
            }
            QLineEdit:focus { border-color: #FF0080; }
            QPushButton {
                padding: 8px 16px; border: 1px solid rgba(255,0,128,0.06); border-radius: 6px;
                background: transparent; color: #7050A0; font-size: 12px; font-family: "Consolas";
            }
            QPushButton:hover { background: rgba(255,0,128,0.06); color: #D0A0D0; }
            QPushButton#sendBtn {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #C00060, stop:1 #7000D0);
                color: #FFF; border: none; font-weight: bold;
            }
            QPushButton#micToggle:checked { background: #666; color: white; }
            QScrollBar:vertical { background: transparent; width: 6px; }
            QScrollBar::handle:vertical { background: rgba(255,0,128,0.08); border-radius: 3px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QSlider::groove:horizontal { height: 4px; background: rgba(255,0,128,0.08); border-radius: 2px; }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #1A0030; border: 2px solid #FF0080; border-radius: 7px;
            }
            QComboBox {
                padding: 8px 12px; border: 1px solid rgba(255,0,128,0.08); border-radius: 6px;
                background: rgba(20,0,40,0.3); color: #D0C0E0; font-size: 12px;
            }
            QComboBox QAbstractItemView {
                background: #080518; color: #D0C0E0; border: 1px solid rgba(255,0,128,0.08);
                selection-background-color: rgba(255,0,128,0.15);
            }
            QProgressBar { border: none; background: rgba(255,0,128,0.04); border-radius: 4px; }
            QProgressBar::chunk { background: #FF0080; border-radius: 4px; }
            #settingsDialog { background: #080518; color: #D0C0F0; border: 1px solid rgba(255,0,128,0.1); border-radius: 16px; }
            #settingsHeader { border-bottom: 1px solid rgba(255,0,128,0.1); }
            #themeCard { background: rgba(20,0,40,0.2); border: 2px solid rgba(255,0,128,0.08); border-radius: 10px; padding: 12px; }
            #themeCard:hover { border-color: #FF0080; }
            #themeCard[active="true"] { border-color: #FF0080; }
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #E0C0FF; }

            /* === MUSIC PANEL - TOP === */
            #musicTop {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 rgba(10,0,25,0.95), stop:1 rgba(4,0,12,0.98));
            }
            QLabel#trackArtist { font-size: 11px; color: rgba(224,192,255,0.45); }
            QLabel#lyricLine { font-size: 11px; color: rgba(220,180,255,0.35); padding: 0 20px; }
            QLabel#timeLabel { font-size: 10px; color: rgba(224,192,255,0.3); }
            QLabel#albumCover {
                border-radius: 70px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #200040, stop:1 #100020);
                border: 3px solid rgba(255,0,128,0.2);
            }
            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: rgba(255,0,128,0.1); border-radius: 2px;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #E0C0FF; border: 2px solid #FF0080; border-radius: 6px;
            }
            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid rgba(255,0,128,0.1); border-radius: 8px;
                background: rgba(255,0,128,0.04); color: rgba(224,192,255,0.4);
            }
            QPushButton#miniBtn:hover { background: rgba(255,0,128,0.12); color: #E0C0FF; }
            /* === INFO BUTTONS === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 12px;
                border: 1px solid rgba(255,0,128,0.1);
                background: rgba(255,0,128,0.04); color: rgba(224,192,255,0.4);
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: rgba(255,0,128,0.12); color: #E0C0FF; }
            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: rgba(255,0,128,0.1); border-radius: 2px;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #1A0030; border: 2px solid #FF0080; border-radius: 7px;
            }
            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 20px; border: 1px solid rgba(255,0,128,0.12);
                background: rgba(255,0,128,0.04); color: rgba(224,192,255,0.5);
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: rgba(255,0,128,0.12); color: #E0C0FF; }
            QPushButton#playBtn {
                border-radius: 28px; border: none;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #FF0080, stop:1 #7000D0);
                color: #FFF; font-size: 18px;
            }
            QPushButton#playBtn:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #FF3399, stop:1 #8810E0); }
            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }
            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #050510; }
            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid rgba(255,0,128,0.1);
                border-radius: 20px; background: rgba(20,0,40,0.3);
                color: #D0C8E0; font-size: 12px;
            }
            QLineEdit#searchInput:focus { border-color: #FF0080; }
            QLineEdit#searchInput::placeholder { color: rgba(208,192,224,0.2); }
            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 8px;
                background: transparent; color: rgba(208,192,224,0.3);
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: rgba(208,192,224,0.6); background: rgba(255,0,128,0.06); }
            QPushButton#tabBtn:checked { color: #E0C0FF; background: rgba(255,0,128,0.12); }
            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: rgba(208,192,224,0.5); font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 6px; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: rgba(255,0,128,0.08); color: #D0C0E0; }
            QListWidget#songList::item:selected { background: rgba(255,0,128,0.18); color: #E0C0FF; }
        """,
    },

    "t6_paper": {
        "name": "纸墨书香",
        "desc": "Kindle · 零干扰",
        "colors": {
            "bg": "#FDFBF7", "bg_dark": "#F5F0E8", "bg_chat": "#FDFBF7",
            "fg": "#1A1A1A", "fg_light": "#1A1A1A",
            "accent": "#1A1A1A", "accent_hover": "#444444",
            "border": "#E0E0E0", "border_light": "#F0F0F0",
            "muted": "#888888",
            "bubble_assistant": "#FFFFFF", "bubble_user": "#1A1A1A",
            "bubble_user_fg": "#FDFBF7",
            "input_bg": "#FFFFFF", "input_border": "#D0D0D0",
            "btn_primary": "#1A1A1A", "btn_primary_fg": "#FDFBF7",
            "status_dot": "#1A1A1A", "danger": "#E81123",
        },
        "qss": """
            QMainWindow { background: #FDFBF7; color: #1A1A1A; }
            #musicPanel {
                background: #F5F0E8; color: #1A1A1A; border-right: 1px solid #D0D0D0;
            }
            #chatPanel { background: #FDFBF7; }
            #chatHeader { color: #1A1A1A; font-weight: bold; font-size: 13px; padding: 8px 12px; }
            QLineEdit {
                padding: 10px 14px; border: 1px solid #D0D0D0; border-radius: 0;
                background: #FFF; color: #1A1A1A; font-size: 13px; font-style: italic;
            }
            QLineEdit:focus { border-color: #1A1A1A; }
            QPushButton {
                padding: 8px 16px; border: 1px solid #E0E0E0; border-radius: 0;
                background: transparent; color: #888; font-size: 12px;
            }
            QPushButton:hover { background: #F0F0F0; color: #1A1A1A; }
            QPushButton#sendBtn {
                background: #1A1A1A; color: #FDFBF7; border: none; font-weight: normal; border-radius: 0;
            }
            QPushButton#sendBtn:hover { background: #333; }
            QPushButton#micToggle { border: 1px solid #E0E0E0; border-radius: 0; }
            QPushButton#micToggle:checked { background: #1A1A1A; color: #FDFBF7; }
            QScrollBar:vertical { background: transparent; width: 6px; }
            QScrollBar::handle:vertical { background: #D0D0D0; border-radius: 0; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QSlider::groove:horizontal { height: 4px; background: #E0E0E0; border-radius: 0; }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #FDFBF7; border: 2px solid #1A1A1A; border-radius: 0;
            }
            QComboBox {
                padding: 8px 12px; border: 1px solid #E0E0E0; border-radius: 0;
                background: #FFF; color: #1A1A1A; font-size: 12px;
            }
            QComboBox QAbstractItemView {
                background: #FFF; color: #1A1A1A; border: 1px solid #E0E0E0;
                selection-background-color: #E0E0E0;
            }
            QProgressBar { border: none; background: #E0E0E0; border-radius: 0; }
            QProgressBar::chunk { background: #1A1A1A; border-radius: 0; }
            #settingsDialog { background: #FDFBF7; color: #1A1A1A; border: 1px solid #E0E0E0; border-radius: 0; }
            #settingsHeader { border-bottom: 1px solid #E0E0E0; }
            #themeCard { background: #FFF; border: 2px solid #E0E0E0; border-radius: 0; padding: 12px; }
            #themeCard:hover { border-color: #1A1A1A; }
            #themeCard[active="true"] { border-color: #1A1A1A; }
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #1A1A1A; }

            /* === MUSIC PANEL - TOP === */
            #musicTop { background: #F5F0E8; }
            QLabel#trackArtist { font-size: 11px; color: rgba(26,26,26,0.45); }
            QLabel#lyricLine { font-size: 11px; color: rgba(26,26,26,0.35); padding: 0 20px; }
            QLabel#timeLabel { font-size: 10px; color: rgba(26,26,26,0.3); }
            QLabel#albumCover {
                border-radius: 0;
                background: #F0EBE3;
                border: 2px solid #D0D0D0;
            }
            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: #E0E0E0; border-radius: 0;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #FDFBF7; border: 2px solid #1A1A1A; border-radius: 0;
            }
            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid #E0E0E0; border-radius: 0;
                background: #FFF; color: #888;
            }
            QPushButton#miniBtn:hover { background: #F0F0F0; color: #1A1A1A; }
            /* === INFO BUTTONS === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 0;
                border: 1px solid #E0E0E0;
                background: #FFF; color: #888;
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: #F0F0F0; color: #1A1A1A; }
            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: #E0E0E0; border-radius: 0;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #FDFBF7; border: 2px solid #1A1A1A; border-radius: 0;
            }
            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 0; border: 1px solid #E0E0E0;
                background: #FFF; color: #555;
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: #F0F0F0; color: #1A1A1A; }
            QPushButton#playBtn {
                border-radius: 0; border: none;
                background: #1A1A1A; color: #FDFBF7;
                font-size: 18px;
            }
            QPushButton#playBtn:hover { background: #333; }
            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }
            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #FDFBF7; }
            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid #D0D0D0;
                border-radius: 0; background: #FFF;
                color: #1A1A1A; font-size: 12px; font-style: italic;
            }
            QLineEdit#searchInput:focus { border-color: #1A1A1A; }
            QLineEdit#searchInput::placeholder { color: #AAA; }
            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 0;
                background: transparent; color: #888;
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: #555; background: #F0F0F0; }
            QPushButton#tabBtn:checked { color: #1A1A1A; background: #E0E0E0; }
            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: #555; font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 0; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: #F5F5F5; color: #1A1A1A; }
            QListWidget#songList::item:selected { background: #E0E0E0; color: #1A1A1A; }
        """,
    },

    "t7_spotify": {
        "name": "Spotify 暗色",
        "desc": "暗黑 · 极简律动",
        "colors": {
            "bg": "#121212",
            "bg_dark": "#0A0A0A",
            "bg_chat": "#121212",
            "fg": "#EEEEEE",
            "fg_light": "#CCCCCC",
            "accent": "#1DB954",
            "accent_hover": "#1ED760",
            "border": "rgba(255,255,255,0.08)",
            "border_light": "rgba(255,255,255,0.04)",
            "muted": "#777777",
            "bubble_assistant": "rgba(255,255,255,0.04)",
            "bubble_user": "rgba(29,185,84,0.25)",
            "bubble_user_fg": "#FFFFFF",
            "input_bg": "rgba(255,255,255,0.05)",
            "input_border": "rgba(255,255,255,0.08)",
            "btn_primary": "#1DB954",
            "btn_primary_fg": "#000000",
            "status_dot": "#1DB954",
            "danger": "#EF4444",
        },
        "qss": """
            /* === MAIN WINDOW === */
            QMainWindow { background: #121212; color: #EEE; }

            /* === MUSIC PANEL === */
            #musicPanel {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #1A1A1A, stop:1 #121212);
                color: #EEE;
                border-right: 1px solid rgba(255,255,255,0.06);
            }

            /* === CHAT AREA === */
            #chatPanel { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #121212, stop:1 #181818); }
            #chatHeader { color: #EEE; font-weight: bold; font-size: 13px; padding: 8px 12px; }

            /* === STATUS BAR === */
            #statusBar { color: #777; font-size: 11px; }

            /* === INPUT & BUTTONS === */
            QLineEdit {
                padding: 10px 14px; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;
                background: rgba(255,255,255,0.05); color: #DDD; font-size: 13px;
            }
            QLineEdit:focus { border-color: #1DB954; }

            QPushButton {
                padding: 8px 16px; border: 1px solid rgba(255,255,255,0.06); border-radius: 6px;
                background: transparent; color: #777; font-size: 12px;
                font-family: "Microsoft YaHei";
            }
            QPushButton:hover { background: rgba(255,255,255,0.06); color: #CCC; }

            QPushButton#sendBtn {
                background: #1DB954; color: #000; border: none; font-weight: bold;
                padding: 10px 20px; border-radius: 20px;
            }
            QPushButton#sendBtn:hover { background: #1ED760; }

            QPushButton#micToggle {
                border: 1px solid rgba(255,255,255,0.06); border-radius: 6px; padding: 6px 14px;
            }
            QPushButton#micToggle:checked { background: #555; color: white; border-color: #555; }

            /* === SCROLLBAR === */
            QScrollBar:vertical {
                background: transparent; width: 6px; border: none;
            }
            QScrollBar::handle:vertical {
                background: rgba(255,255,255,0.1); border-radius: 3px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

            /* === SLIDER === */
            QSlider::groove:horizontal {
                height: 4px; background: rgba(255,255,255,0.1); border-radius: 2px;
            }
            QSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #282828; border: 2px solid #1DB954; border-radius: 7px;
            }

            /* === COMBOBOX === */
            QComboBox {
                padding: 8px 12px; border: 1px solid rgba(255,255,255,0.08); border-radius: 6px;
                background: rgba(255,255,255,0.05); color: #DDD; font-size: 12px;
            }
            QComboBox:hover { border-color: #1DB954; }
            QComboBox QAbstractItemView {
                background: #181818; color: #DDD; border: 1px solid rgba(255,255,255,0.08);
                selection-background-color: rgba(29,185,84,0.2);
            }

            /* === PROGRESS BAR === */
            QProgressBar {
                border: none; background: rgba(255,255,255,0.04); border-radius: 4px; text-align: center;
            }
            QProgressBar::chunk { background: #1DB954; border-radius: 4px; }

            /* === SETTINGS DIALOG === */
            #settingsDialog {
                background: #181818; color: #EEE;
                border: 1px solid rgba(255,255,255,0.06); border-radius: 16px;
            }
            #settingsHeader { border-bottom: 1px solid rgba(255,255,255,0.06); padding: 14px 18px; font-weight: bold; }
            #themeCard {
                background: rgba(255,255,255,0.03); border: 2px solid rgba(255,255,255,0.06);
                border-radius: 10px; padding: 12px;
            }
            #themeCard:hover { border-color: #1DB954; }
            #themeCard[active="true"] { border-color: #1DB954; }

            /* === LABELS === */
            QLabel { font-family: "Microsoft YaHei"; }
            QLabel#title { font-size: 14px; font-weight: bold; }

            /* === MUSIC PANEL - TOP === */
            #musicTop {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #1A1A1A, stop:1 #121212);
            }
            QLabel#trackName { font-size: 16px; font-weight: bold; color: #EEE; }
            QLabel#trackArtist { font-size: 11px; color: rgba(255,255,255,0.4); }
            QLabel#lyricLine { font-size: 11px; color: rgba(255,255,255,0.35); padding: 0 20px; }
            QLabel#timeLabel { font-size: 10px; color: rgba(255,255,255,0.3); }

            QLabel#albumCover {
                border-radius: 8px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #1DB954, stop:1 #169C46);
                border: none;
            }

            /* === INFO BUTTONS === */
            QPushButton#infoBtn {
                padding: 4px 12px; border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.08);
                background: rgba(255,255,255,0.04); color: rgba(255,255,255,0.4);
                font-size: 10px;
            }
            QPushButton#infoBtn:hover { background: rgba(255,255,255,0.08); color: #EEE; }

            /* === VOLUME === */
            QSlider#volumeSlider::groove:horizontal {
                height: 3px; background: rgba(255,255,255,0.08); border-radius: 2px;
            }
            QSlider#volumeSlider::handle:horizontal {
                width: 12px; height: 12px; margin: -4px 0;
                background: #EEE; border: 2px solid #1DB954; border-radius: 6px;
            }

            /* === MINI BUTTONS === */
            QPushButton#miniBtn {
                border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;
                background: rgba(255,255,255,0.03); color: rgba(255,255,255,0.4);
            }
            QPushButton#miniBtn:hover { background: rgba(255,255,255,0.08); color: #EEE; }

            /* === PROGRESS === */
            QSlider#progressSlider::groove:horizontal {
                height: 3px; background: rgba(255,255,255,0.08); border-radius: 2px;
            }
            QSlider#progressSlider::handle:horizontal {
                width: 14px; height: 14px; margin: -5px 0;
                background: #282828; border: 2px solid #1DB954; border-radius: 7px;
            }

            /* === CONTROL BUTTONS === */
            QPushButton#ctrlBtn {
                border-radius: 20px; border: 1px solid rgba(255,255,255,0.08);
                background: rgba(255,255,255,0.03); color: rgba(255,255,255,0.5);
                font-size: 14px;
            }
            QPushButton#ctrlBtn:hover { background: rgba(255,255,255,0.08); color: #EEE; }

            QPushButton#playBtn {
                border-radius: 28px; border: none;
                background: #1DB954; color: #000;
                font-size: 20px;
            }
            QPushButton#playBtn:hover { background: #1ED760; }

            /* === COLLAPSE BAR === */
            #collapseBar {
                background: transparent; min-height: 18px; max-height: 18px;
            }

            /* === MUSIC PANEL - BOTTOM === */
            #musicBottom { background: #121212; }

            /* === SEARCH === */
            QLineEdit#searchInput {
                padding: 10px 16px; border: 1px solid rgba(255,255,255,0.08);
                border-radius: 20px; background: rgba(255,255,255,0.04);
                color: #EEE; font-size: 12px;
            }
            QLineEdit#searchInput:focus { border-color: #1DB954; }
            QLineEdit#searchInput::placeholder { color: rgba(255,255,255,0.2); }

            /* === TABS === */
            QPushButton#tabBtn {
                padding: 8px 12px; border: none; border-radius: 8px;
                background: transparent; color: rgba(255,255,255,0.3);
                font-size: 11px; font-weight: 700;
            }
            QPushButton#tabBtn:hover { color: rgba(255,255,255,0.6); background: rgba(255,255,255,0.03); }
            QPushButton#tabBtn:checked { color: #EEE; background: rgba(255,255,255,0.08); }

            /* === SONG LIST === */
            QListWidget#songList {
                border: none; background: transparent; outline: none;
                color: rgba(255,255,255,0.55); font-size: 11px;
            }
            QListWidget#songList::item {
                padding: 7px 8px; border-radius: 6px; margin: 1px 0;
            }
            QListWidget#songList::item:hover { background: rgba(255,255,255,0.04); color: #EEE; }
            QListWidget#songList::item:selected { background: rgba(29,185,84,0.12); color: #EEE; }
        """,
    },
}


def get_theme(theme_name=None):
    """Get theme by name, default to t1_vintage."""
    if theme_name not in THEMES:
        theme_name = "t1_vintage"
    return THEMES[theme_name]


def list_themes():
    """List all available themes."""
    return [(key, val["name"], val["desc"]) for key, val in THEMES.items()]


def get_stylesheet(theme_name=None):
    """Get the QSS stylesheet for a theme."""
    theme = get_theme(theme_name)
    return theme.get("qss", "")


def get_color(theme_name, color_key):
    """Get a specific color from a theme."""
    theme = get_theme(theme_name)
    return theme.get("colors", {}).get(color_key, "#000000")
