# Voice Chat — 项目交接文档

## 项目概述

一个 PyQt6 桌面应用，集成 **AI 语音助手** + **网易云音乐播放器**。
左侧音乐面板 + 右侧 AI 聊天，支持语音/文字交互。

## 如何运行

```bash
cd VoiceChat_package
pip install -r requirements.txt
python launcher.py
```

首次运行需要配置 API Key（设置 → API 标签页）。

## 目录结构

```
VoiceChat_package/
├── launcher.py              # 入口
├── requirements.txt
├── netease_api/             # 网易云音乐 Node.js API 服务器
│   ├── server.js            # 启动: node server.js 10720
│   └── node_modules/        # npm install 自动生成
├── stt/                     # 语音转文字模块 (faster-whisper)
│   ├── engine.py            # Transcriber 类
│   ├── recorder.py
│   └── cli.py
└── voice_chat/              # 主代码
    ├── __init__.py
    ├── agent.py             # AI Agent（工具定义、系统提示、execute_tool）
    ├── chat_manager.py      # 对话管理（调用 LLM API）
    ├── config.py            # 配置读写 (~/.voice_chat_config.json)
    ├── music_backend.py     # Python ↔ Node.js API 桥接层
    ├── player.py            # 音频播放 (sounddevice + ffmpeg)
    ├── themes.py            # 6 套 QSS 主题（复古黑胶/极光梦境/石灰岩/午夜工作室/霓虹脉动/纸墨书香）
    ├── tts.py               # 文字转语音 (edge-tts + pyttsx3 fallback)
    ├── vad.py               # 语音活动检测
    └── gui/
        ├── __init__.py
        ├── main_window.py   # 主窗口（布局、信号连接、音乐控制、全屏歌词）
        ├── chat_widget.py   # 聊天气泡组件
        ├── music_panel.py   # 音乐面板（封面、歌词、弹幕、控制、搜索、列表）
        ├── settings_dialog.py # 设置对话框（外观/音频/API 三标签）
        └── worker.py        # 后台线程（VAD → STT → LLM → TTS 循环）
```

## 技术栈

| 层 | 技术 |
|----|------|
| GUI | PyQt6 |
| STT | faster-whisper (medium 模型, CPU) |
| LLM | DeepSeek / Anthropic / OpenAI |
| TTS | edge-tts (微软免费 TTS) |
| 音频播放 | sounddevice + soundfile + imageio-ffmpeg |
| 音乐 API | NeteaseCloudMusicApi (Node.js, npm 包) |

## 已实现功能

### AI 对话
- [x] 语音/文字双模式输入
- [x] STT (faster-whisper medium 模型, 中文优化)
- [x] TTS 整段合成 (edge-tts)
- [x] AI 回复时麦克风实时检测打断 (barge-in)
- [x] 流式 LLM 调用 (DeepSeek/Anthropic/OpenAI)
- [x] 工具调用：run_python, run_shell, web_search, web_fetch, get_weather, get_date_info
- [x] 系统托盘最小化

### 音乐播放器
- [x] 搜索歌曲 / 点击列表播放
- [x] 播放/暂停 / 上一首 / 下一首
- [x] 音量滑块控制
- [x] 进度条
- [x] 当前歌词显示
- [x] 全屏滚动歌词弹窗
- [x] 评论弹幕（播放时从网易云获取热门评论）
- [x] 标签浏览：推荐/热榜/歌单/最近 (搜索关键词 fallback)
- [x] 播放器面板可折叠（点击细条收起搜索和列表，封面放大）
- [x] AI agent 工具：search_music, control_music
- [x] 语音指令：下一首、暂停音乐、打开弹幕 等
- [x] AI 说"帮我播放xxx"自动搜索并播放第一首可播歌曲

### UI
- [x] 6 套主题（设置 → 外观 切换）
- [x] 左侧音乐面板 + 右侧聊天面板
- [x] 音乐面板可折叠（点 🎵 按钮）
- [x] 黑胶唱片风格封面 (Vintage 主题)

### 设置
- [x] 外观：主题选择器（6 主题卡片）
- [x] 音频：麦克风设备、增益、TTS 语音、音量、语速、麦克风测试
- [x] API：提供商、模型、API Key

## 已知问题

1. **评论和歌单 API 需登录**：`/comment/music` 和 `/top/playlist` 端点在不登录时返回空。需要实现网易云扫码登录来获取完整功能。
2. **部分歌曲 VIP 限制**：`get_song_url` 对 VIP 歌曲返回 None，代码会自动跳过并尝试下一首。
3. **STT 准确率**：faster-whisper medium 模型对中文准确率尚可但非完美，可考虑升级到 large 模型（需要更多内存）。
4. **Node.js 服务器稳定性**：偶发连接被拒，已添加自动重启和重试逻辑。
5. **音乐面板在其他主题下样式不完整**：目前只有 t1_vintage 主题有完整的音乐面板 QSS，其他 5 个主题的音乐面板样式待补充。

## 关键配置

- 配置文件：`~/.voice_chat_config.json`
- 音乐 API 端口：`10720`
- STT 模型：faster-whisper medium (CPU, int8)
- 默认 TTS 语音：`zh-CN-XiaoxiaoNeural`

## 关键信号/事件流

```
用户语音 → VAD 检测 → STT 转写 → LLM 生成回复 → TTS 合成 → 播放音频
                                              ↘ 工具调用 (search_music 等)
                                                   → music_command 信号 → 主窗口播放
```

## AI Agent 的音乐工具

LLM 可以调用两个音乐工具：
- `search_music(keyword)` → 搜索歌曲，返回列表。worker 自动触发 `search_and_play:keyword` 播放第一首。
- `control_music(action)` → 控制播放 (play/pause/next/prev/danmaku_on/danmaku_off)。返回 `MUSIC_CMD:xxx`，worker 识别后发射 `music_command` 信号。
