"""ConversationWorker — runs VAD→STT→LLM→TTS loop in a background thread."""

import json
import os
import sys
import threading

import numpy as np
import sounddevice as sd
from PyQt6.QtCore import QThread, pyqtSignal

_tools_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _tools_dir not in sys.path:
    sys.path.insert(0, _tools_dir)


class ConversationWorker(QThread):
    """Background thread that runs the voice conversation loop."""

    state_changed = pyqtSignal(str)
    message_added = pyqtSignal(str, str)
    mic_level = pyqtSignal(float)
    error_occurred = pyqtSignal(str)
    tool_used = pyqtSignal(str, str, str)  # tool_name, args, result
    music_command = pyqtSignal(str)  # music control commands from voice
    tool_approval_requested = pyqtSignal(str, str)  # tool_name, args_display — worker waits for approval
    tts_active_changed = pyqtSignal(bool)  # True when TTS starts, False when TTS ends

    _HIGH_RISK_TOOLS = {"run_python", "run_shell", "write_file"}

    def __init__(self, device=None, model=None, voice=None, rate="+10%", volume=80, mic_gain=100):
        super().__init__()
        self._device = device
        self._model = model
        self._voice = voice
        self._rate = rate
        self._volume = volume / 100.0
        self._mic_gain = mic_gain / 100.0  # convert percentage to multiplier
        self._running = False
        self._paused = False
        self._immersive_mode = False  # manual immersive mode toggle
        self._interrupt_tts = False
        self._interrupt_vad = False
        self._pending_text = None
        self._lock = threading.Lock()
        self._tool_approval_event = threading.Event()
        self._tool_approved = False
        self._tool_approval_timeout = 30.0  # seconds

    # ---- Public API (thread-safe) ----

    def submit_text(self, text):
        """Inject text from keyboard, skip VAD+STT."""
        with self._lock:
            self._pending_text = text
        self._interrupt_vad = True
        self._interrupt_tts = True  # stop previous TTS playback
        from voice_chat.player import stop_playback
        stop_playback()

    def pause(self):
        self._paused = True
        self._interrupt_vad = True
        self._interrupt_tts = True
        from voice_chat.player import stop_playback
        stop_playback()

    def resume(self):
        self._paused = False
        self._interrupt_vad = True  # restart VAD cycle

    def set_immersive_mode(self, enabled):
        """Manual immersive mode toggle — suppress voice recognition entirely."""
        self._immersive_mode = enabled

    def interrupt(self):
        """Interrupt current TTS, go back to listening."""
        self._interrupt_tts = True
        from voice_chat.player import stop_playback
        stop_playback()

    def stop(self):
        self._running = False
        self._interrupt_vad = True
        self._interrupt_tts = True
        self._tool_approved = False
        self._tool_approval_event.set()  # unblock any pending approval wait
        from voice_chat.player import stop_playback
        stop_playback()

    def approve_tool(self, approved):
        """Called from main thread to approve or deny a pending tool call."""
        self._tool_approved = approved
        self._tool_approval_event.set()

    # ---- Main loop ----

    def run(self):
        from voice_chat import VoiceActivityDetector, ChatManager
        from voice_chat.vad import auto_select_device

        self._running = True
        self._tts_gen = 0
        self._tts_lock = threading.Lock()

        try:
            chat = ChatManager(model=self._model)
        except SystemExit:
            self.error_occurred.emit("No API key found. Set DEEPSEEK_API_KEY or ANTHROPIC_API_KEY.")
            return

        self.state_changed.emit("idle")
        self.message_added.emit("system", f"Backend: {chat.backend}, Model: {chat._model}")

        # Report CUDA availability for STT
        try:
            import torch
            if torch.cuda.is_available():
                self.message_added.emit("system", f"GPU: {torch.cuda.get_device_name(0)}")
            else:
                self.message_added.emit("system", "GPU: N/A (CPU mode)")
        except ImportError:
            pass

        self.state_changed.emit("loading")
        # Try medium first, fall back to small, report which model loaded
        transcriber = _load_transcriber(lambda m: self.message_added.emit("system", m))
        vad = VoiceActivityDetector()

        if self._device is None:
            self._device = auto_select_device()
            if self._device is not None:
                self.message_added.emit("system", f"Mic: device {self._device}")

        sample_rate = 16000
        block_size = 480

        self.state_changed.emit("idle")

        # Calibrate VAD noise floor with 2s ambient audio
        try:
            calib_audio = sd.rec(int(sample_rate * 2), samplerate=sample_rate, channels=1,
                                  dtype="float32", device=self._device, blocking=True)
            sd.wait()
            vad.calibrate(calib_audio.flatten(), sample_rate)
        except Exception:
            pass

        while self._running:
            # --- Pause check ---
            if self._paused:
                self.state_changed.emit("paused")
                while self._paused and self._running:
                    self.msleep(100)
                if not self._running:
                    break
                self.state_changed.emit("idle")
                self._interrupt_vad = False

            # --- Check for keyboard text input ---
            with self._lock:
                text = self._pending_text
                self._pending_text = None

            if text:
                self._interrupt_vad = False
                self.message_added.emit("user", text)
                exit_phrases = {"quit", "exit", "退出", "再见", "拜拜"}
                if text.strip().lower() in exit_phrases:
                    self.message_added.emit("system", "Goodbye!")
                    continue
                # Route music commands from text input too
                cmd = _match_voice_command(text)
                if cmd:
                    self._handle_voice_command(cmd, chat)
                    continue
                cmd = _fuzzy_music_match(text)
                if cmd:
                    self.music_command.emit(cmd)
                    self.message_added.emit("system", f"[文本指令] {cmd}")
                    self.state_changed.emit("idle")
                    continue
                self._process_response(chat, text)
                continue

            # --- VAD listening ---
            self._interrupt_vad = False
            all_frames = []
            got_speech = False
            speech_start_frame = 0
            silence_after_speech = 0
            total_frames = 0
            last_emit_time = [0]
            stream_done = threading.Event()

            def vad_callback(indata, _frames, _time, _status):
                nonlocal got_speech, speech_start_frame, silence_after_speech, total_frames

                if self._interrupt_vad or self._paused or not self._running:
                    stream_done.set()
                    raise sd.CallbackStop()

                all_frames.append(indata.copy())
                total_frames += 1

                frame_float = indata.flatten().astype(np.float32)
                level = float(np.sqrt(np.mean(frame_float ** 2)))

                # Throttle UI updates to every 200ms
                import time as _time
                now = _time.time()
                if now - last_emit_time[0] > 0.2:
                    self.mic_level.emit(min(level / 0.05, 1.0))
                    last_emit_time[0] = now

                # Speech detection using VAD
                if vad.is_speech(frame_float):
                    if not got_speech:
                        got_speech = True
                        speech_start_frame = total_frames
                        self.state_changed.emit("listening")
                    silence_after_speech = 0
                elif got_speech:
                    silence_after_speech += 1

                # Stop: 1.2s silence after speech, or 10s max
                if got_speech and silence_after_speech >= 40:  # 40 * 30ms = 1.2s
                    stream_done.set()
                    raise sd.CallbackStop()
                if total_frames >= 330:  # 10s max
                    stream_done.set()
                    raise sd.CallbackStop()

            stream = sd.InputStream(
                samplerate=sample_rate, channels=1, dtype="float32",
                blocksize=block_size, device=self._device, callback=vad_callback,
            )

            try:
                stream.start()
                stream_done.wait(timeout=10)
            except Exception:
                pass
            finally:
                try:
                    stream.stop()
                    stream.close()
                except Exception:
                    pass

            if not self._running or self._paused:
                self.state_changed.emit("paused" if self._paused else "idle")
                continue

            if not got_speech or len(all_frames) < 10:
                self.state_changed.emit("idle")
                continue

            # Suppress voice recognition when immersive mode is enabled
            if self._immersive_mode:
                self.state_changed.emit("idle")
                continue

            # Build audio and apply mic gain
            audio = np.concatenate(all_frames, axis=0).flatten()
            if self._mic_gain != 1.0:
                audio = np.clip(audio * self._mic_gain, -1.0, 1.0).astype(np.float32)
            if len(audio) / sample_rate < 0.5:
                self.state_changed.emit("idle")
                continue

            # Trim silence to speed up transcription (energy-based, fast)
            audio = _trim_silence(audio, sample_rate)

            # Transcribe
            self.state_changed.emit("transcribing")
            try:
                user_text = transcriber.transcribe_array(audio, sample_rate)
            except Exception as e:
                self.error_occurred.emit(f"Transcription error: {e}")
                self.state_changed.emit("idle")
                continue

            if not user_text or not user_text.strip():
                self.state_changed.emit("idle")
                continue

            self.message_added.emit("user", user_text)

            # --- Voice commands ---
            cmd = _match_voice_command(user_text)
            if cmd:
                self._handle_voice_command(cmd, chat)
                continue

            # --- Fuzzy music command fallback (handles imperfect STT) ---
            cmd = _fuzzy_music_match(user_text)
            if cmd:
                self.music_command.emit(cmd)
                self.message_added.emit("system", f"[模糊匹配] {cmd}")
                self.state_changed.emit("idle")
                continue

            # --- Normal AI chat ---
            self._process_response(chat, user_text)

    def _start_barge_monitor(self):
        """Monitor mic during TTS playback. Triggers interrupt when user speaks."""
        import numpy as np
        import sounddevice as _sd

        running = [True]
        speech_count = [0]

        def callback(indata, _frames, _time, _status):
            if not running[0]:
                raise _sd.CallbackStop()
            energy = float(np.sqrt(np.mean(indata.astype(np.float64) ** 2)))
            if energy > 0.008:
                speech_count[0] += 1
                if speech_count[0] >= 5:
                    self._interrupt_tts = True
                    from voice_chat.player import stop_playback as _sp
                    _sp()
                    running[0] = False
                    raise _sd.CallbackStop()
            else:
                speech_count[0] = max(0, speech_count[0] - 1)

        try:
            stream = _sd.InputStream(samplerate=16000, channels=1, dtype="float32",
                                     blocksize=480, device=self._device, callback=callback)
            stream.start()
        except Exception:
            return lambda: None

        def stop():
            running[0] = False
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass

        return stop

    def _process_response(self, chat, user_text):
        """LLM + TTS pipeline. Streaming synthesis + playback."""
        from voice_chat.player import play_wav as _play_wav

        def on_tool(name, args, result):
            args_str = json.dumps(args, ensure_ascii=False)[:200]
            result_str = str(result)[:300]
            self.tool_used.emit(name, args_str, result_str)
            # Route music control commands
            if isinstance(result, str) and result.startswith("MUSIC_CMD:"):
                action = result[len("MUSIC_CMD:"):].strip()
                self.music_command.emit(action)

        def before_tool(name, args):
            if name not in self._HIGH_RISK_TOOLS:
                return False  # not denied
            if self._interrupt_tts or self._paused or not self._running:
                return True
            args_display = json.dumps(args, ensure_ascii=False)[:500]
            self._tool_approval_event.clear()
            self._tool_approved = False
            self.tool_approval_requested.emit(name, args_display)
            # Wait for user response (or timeout / stop)
            if not self._tool_approval_event.wait(timeout=self._tool_approval_timeout):
                self.message_added.emit("system", f"[工具 {name} 等待超时，已跳过]")
                return True  # timeout = denied
            return not self._tool_approved

        self.state_changed.emit("thinking")

        import os as _os2
        try:
            response = chat.agent_chat(
                user_text,
                on_tool_call=on_tool,
                before_tool_call=before_tool,
                max_iterations=8,
                interrupt_check=lambda: self._interrupt_tts or self._paused or not self._running,
            )
        except Exception as _e:
            self.error_occurred.emit(f"API call failed: {_e}")
            self.state_changed.emit("idle")
            return

        if response is None:
            self.error_occurred.emit("API error, try again.")
            self.state_changed.emit("idle")
            return

        # Reset interrupt flag — this is a fresh TTS session
        self._interrupt_tts = False

        if self._paused or not self._running:
            if response and response.strip():
                self.message_added.emit("assistant", response)
            self.state_changed.emit("idle")
            return

        self.message_added.emit("assistant", response)
        self.state_changed.emit("speaking")

        with self._tts_lock:
            self._tts_gen += 1
            gen = self._tts_gen

        def speak(gen):
            from voice_chat.tts import split_sentences, synthesize, synthesize_stream_batch, TTS_ENGINE

            sentences = split_sentences(response)

            if not sentences:
                self.state_changed.emit("idle")
                return

            def barge_check():
                return self._interrupt_tts or not self._running

            # Start barge-in mic monitor (auto-interrupt when user speaks)
            barge_stop = self._start_barge_monitor()

            results = synthesize_stream_batch(sentences, voice=self._voice, rate=self._rate)

            if not results:
                barge_stop()
                self.error_occurred.emit("TTS 合成失败，请检查语音模型是否已下载")
                self.state_changed.emit("idle")
                return

            # Signal music to pause during TTS
            self.tts_active_changed.emit(True)

            for sentence, wav_path in results:
                if barge_check():
                    try: os.unlink(wav_path)
                    except OSError: pass
                    break

                with self._tts_lock:
                    stale = (gen != self._tts_gen)
                if stale:
                    try: os.unlink(wav_path)
                    except OSError: pass
                    break

                try:
                    _play_wav(wav_path, volume=self._volume, interrupt_check=barge_check)
                except Exception:
                    pass
                finally:
                    try: os.unlink(wav_path)
                    except OSError: pass

            barge_stop()
            self.tts_active_changed.emit(False)

            with self._tts_lock:
                if gen == self._tts_gen and self._running:
                    self.state_changed.emit("idle")

        threading.Thread(target=speak, args=(gen,), daemon=True).start()

    def _handle_voice_command(self, cmd, chat):
        """Handle voice commands. Music commands emitted as signal, others handled inline."""
        music_cmds = {
            "music_play", "music_pause", "music_next", "music_prev",
            "music_show", "music_hide", "danmaku_on", "danmaku_off",
            "volume_up", "volume_down", "seek_forward", "seek_backward",
            "like", "unlike", "show_lyrics",
            "mode_loop", "mode_single", "mode_shuffle",
        }
        if cmd in music_cmds or cmd.startswith("search_and_play:"):
            self.music_command.emit(cmd)
            self.message_added.emit("system", f"[语音指令] {cmd}")
            self.state_changed.emit("idle")
            return

        if cmd == "pause":
            self.pause()
            self.message_added.emit("system", "已暂停")
        elif cmd == "resume":
            self.resume()
            self.message_added.emit("system", "已恢复监听")
        elif cmd == "exit":
            self.message_added.emit("system", "再见！")
            self.pause()
        elif cmd == "reset":
            chat.reset_history()
            self.message_added.emit("system", "对话已重置")
        elif cmd == "settings":
            self.message_added.emit("system", "请在设置窗口中调整")
        elif cmd == "save":
            self.message_added.emit("system", "请点击保存历史按钮")
        elif cmd == "interrupt":
            self.interrupt()
            self.message_added.emit("system", "已打断")
        self.state_changed.emit("paused" if self._paused else "idle")


# --- Voice commands ---

VOICE_COMMANDS = {
    "暂停": "pause", "暂停监听": "pause", "停止": "pause", "停": "pause",
    "继续": "resume", "开始监听": "resume", "恢复": "resume",
    "退出": "exit", "关闭": "exit",
    "重置": "reset", "重置对话": "reset", "清空": "reset",
    "设置": "settings", "打开设置": "settings",
    "保存": "save", "保存历史": "save", "保存记录": "save",
    "打断": "interrupt", "别说了": "interrupt", "停一下": "interrupt",
    # Music playback
    "继续播放": "music_play", "接着放": "music_play", "播放": "music_play",
    "暂停播放": "music_pause", "暂停音乐": "music_pause", "别放了": "music_pause",
    "下一首": "music_next", "下一曲": "music_next", "切歌": "music_next",
    "上一首": "music_prev", "上一曲": "music_prev",
    # Volume
    "大声一点": "volume_up", "声音大一点": "volume_up", "大点声": "volume_up",
    "小声一点": "volume_down", "声音小一点": "volume_down", "小点声": "volume_down",
    # Seek
    "快进": "seek_forward", "后退": "seek_backward", "快退": "seek_backward",
    # Like
    "收藏这首歌": "like", "加入收藏": "like",
    "取消收藏": "unlike",
    # Lyrics
    "显示歌词": "show_lyrics", "看歌词": "show_lyrics",
    # Panel
    "打开音乐": "music_show", "显示音乐": "music_show",
    "关闭音乐": "music_hide", "隐藏音乐": "music_hide",
    # Danmaku
    "打开弹幕": "danmaku_on", "关闭弹幕": "danmaku_off",
    # Play mode
    "列表循环": "mode_loop", "单曲循环": "mode_single", "随机播放": "mode_shuffle",
}


def _fuzzy_music_match(text):
    """Fallback: check if STT output contains music keywords even if exact match failed.
    Returns a music_command string or None."""
    import re
    t = text.strip().lower().rstrip("。！？.!?，, ")
    if not t:
        return None

    # Try to extract a song keyword from common patterns that might have extra words
    # e.g. "那个播放稻香吧" → extract "稻香"
    m = re.search(r'(?:播放|放一?首?|来一?首|搜(?:索)?|听一?首|帮我放|我想听|我要听|'
                  r'放个?|播一?下|给我放|给我播|帮我播|唱一?首|来点)\s*(.+?)(?:吧|吗|呢|啊|呗|呀|$)', t)
    if m:
        keyword = m.group(1).strip()
        if keyword:
            return f"search_and_play:{keyword}"

    # Contains music control keywords
    if any(w in t for w in ("下一首", "下一曲", "切歌", "换一首", "换首歌")):
        return "music_next"
    if any(w in t for w in ("上一首", "上一曲", "前一首")):
        return "music_prev"
    if any(w in t for w in ("暂停", "别放了", "停一下", "别唱了")):
        return "music_pause"
    if any(w in t for w in ("继续", "接着放", "继续放", "接着唱")):
        return "music_play"
    if any(w in t for w in ("大点声", "大声", "声音大", "音量加")):
        return "volume_up"
    if any(w in t for w in ("小点声", "小声", "声音小", "音量减")):
        return "volume_down"
    if any(w in t for w in ("收藏", "喜欢这首")):
        return "like"
    if any(w in t for w in ("歌词",)):
        return "show_lyrics"
    if any(w in t for w in ("弹幕",)):
        if "关" in t:
            return "danmaku_off"
        return "danmaku_on"
    if any(w in t for w in ("单曲循环",)):
        return "mode_single"
    if any(w in t for w in ("随机", "乱序")):
        return "mode_shuffle"
    if any(w in t for w in ("列表循环", "顺序播放")):
        return "mode_loop"
    if any(w in t for w in ("快进", "前进")):
        return "seek_forward"
    if any(w in t for w in ("快退", "后退", "倒退")):
        return "seek_backward"

    # Contains any song/play keyword → treat as search request
    if any(w in t for w in ("播放", "放首", "来首", "听首", "唱首", "放歌", "来点音乐", "听歌", "放音乐")):
        # Try to extract what to play
        for prefix in ("播放", "放", "来", "听", "唱"):
            idx = t.find(prefix)
            if idx >= 0:
                rest = t[idx + len(prefix):].strip()
                # Remove trailing particles
                rest = re.sub(r'(吧|吗|呢|啊|呗|呀|的|了)+$', '', rest)
                if rest:
                    return f"search_and_play:{rest}"
        return "search_and_play:热门歌曲"

    return None


def _match_voice_command(text):
    """Check if transcribed text is a voice command (exact match or pattern match)."""
    import re
    t = text.strip().lower().rstrip("。！？.!?")
    # Exact match
    if t in VOICE_COMMANDS:
        return VOICE_COMMANDS[t]

    # Natural language music requests → search_and_play
    # "播放xxx" / "放一首xxx" / "来一首xxx" / "搜xxx" / "听一首xxx" / "给我放xxx"
    # "帮我放xxx" / "我想听xxx" / "我要听xxx" / "放个xxx" / "播一下xxx"
    m = re.match(
        r'^(?:播放|放一?首?|来一?首|搜(?:索)?|听一?首|给我放|帮我放|我想听|我要听|'
        r'放个?|播一?下|能不能放|可以放|给我播|帮我播|唱一?首|来点)\s*(.+)$', t)
    if m:
        keyword = m.group(1).strip()
        return f"search_and_play:{keyword}"

    # Bare requests for music: "来点音乐" / "放首歌" / "我想听歌" / "播点音乐"
    if re.match(r'^(来点音乐|放首歌|我想听歌|我要听歌|播点音乐|放点音乐|'
                r'随便来首|随便放|来首音乐|唱首歌)$', t):
        return "search_and_play:热门歌曲"

    return None



def _load_transcriber(report):
    """Load STT model. GPU priority, medium model preferred for Chinese.

    Order: GPU medium -> GPU small -> CPU medium (int8) -> CPU small -> CPU tiny -> Google.
    """
    from stt import Transcriber

    try:
        import torch
        gpu_available = torch.cuda.is_available()
    except ImportError:
        gpu_available = False

    if gpu_available:
        for size in ("medium", "small"):
            try:
                t = Transcriber(model_size=size, device="cuda", compute_type="float16")
                if t._load_model() is not None:
                    report(f"STT: {size} model (GPU)")
                    return t
            except Exception:
                continue

    for size in ("medium", "small", "tiny"):
        try:
            t = Transcriber(model_size=size, device="cpu", compute_type="int8")
            if t._load_model() is not None:
                report(f"STT: {size} model (CPU)")
                return t
        except Exception:
            continue

    t = Transcriber(model_size="tiny", device="cpu", compute_type="int8", fallback=True)
    try:
        t._load_model()
    except Exception:
        pass
    report("STT: Google online fallback")
    return t


def _trim_silence(audio, sample_rate, threshold=0.005, padding_ms=500):
    """Trim leading/trailing silence using energy threshold. Fast, no model needed."""
    import numpy as np
    frame_len = int(sample_rate * 0.03)  # 30ms frames
    n_frames = (len(audio) - frame_len) // frame_len
    if n_frames < 3:
        return audio

    energy = np.array([
        np.sqrt(np.mean(audio[i * frame_len:(i + 1) * frame_len] ** 2))
        for i in range(n_frames)
    ])
    speech_idx = np.where(energy > threshold)[0]
    if len(speech_idx) == 0:
        return audio[:int(sample_rate * 5)]  # fallback: first 5s

    pad_frames = int(padding_ms / 30)
    start = max(0, (speech_idx[0] - pad_frames) * frame_len)
    end = min(len(audio), (speech_idx[-1] + pad_frames) * frame_len)
    return audio[start:end]

