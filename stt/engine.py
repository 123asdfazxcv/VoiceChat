import logging
import os
import numpy as np

# Ensure bundled ffmpeg is on PATH for audio format support
try:
    from imageio_ffmpeg import get_ffmpeg_exe
    _ffmpeg_dir = os.path.dirname(get_ffmpeg_exe())
    if _ffmpeg_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = _ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
except ImportError:
    pass

logger = logging.getLogger(__name__)


class Transcriber:
    """Speech-to-text using faster-whisper (primary) with Google STT fallback."""

    # Comprehensive Chinese hotwords — class-level to avoid per-instance allocation
    def __init__(self, model_size="small", device="auto", compute_type="int8", fallback=True):
        self._model_size = model_size
        self._device = device
        self._compute_type = compute_type
        self._fallback = fallback
        self._model = None

    # Focused hotwords (~180 terms) — only words critical to music control and voice commands.
    # Too many hotwords dilute the biasing effect; general vocabulary is handled fine by Whisper.
    _HOTWORDS = (
        # ── Music control commands (Tier 1 — must be recognized) ──
        "播放 暂停 继续 下一首 上一首 下一曲 上一曲 切歌 音量 静音 "
        "收藏 取消收藏 歌词 显示歌词 弹幕 打开弹幕 关闭弹幕 "
        "单曲循环 列表循环 随机播放 快进 快退 后退 "
        "打开音乐 关闭音乐 显示音乐 隐藏音乐 展开面板 收起面板 "
        "大声一点 小声一点 大点声 小点声 声音大 声音小 "
        "继续播放 暂停播放 接着放 别放了 停止播放 "
        # ── Voice commands (Tier 2) ──
        "退出 重置 重置对话 打断 别说了 停一下 "
        "暂停监听 开始监听 继续监听 打开设置 保存历史 保存记录 "
        "来点音乐 放首歌 我想听歌 随便来首 "
        # ── Popular Chinese artists (Tier 3 — most likely voice-searched) ──
        "周杰伦 陈奕迅 林俊杰 邓紫棋 李荣浩 薛之谦 赵雷 宋冬野 马頔 陈粒 "
        "五月天 孙燕姿 梁静茹 张杰 汪峰 许嵩 朴树 李健 王菲 蔡依林 苏打绿 "
        "万能青年旅店 草东没有派对 告五人 新裤子 痛仰 万青 落日飞车 "
        "刘德华 张学友 张国荣 梅艳芳 张惠妹 张信哲 那英 韩红 刀郎 "
        "许巍 郑钧 崔健 窦唯 何勇 张楚 老狼 水木年华 叶蓓 高晓松 "
        # ── Popular song names (Tier 4 — most likely requested) ──
        "理想三旬 南山南 成都 董小姐 平凡之路 安河桥 南方姑娘 鼓楼 "
        "孤勇者 起风了 稻香 青花瓷 晴天 七里香 夜曲 告白气球 "
        "好久不见 十年 浮夸 蓝莲花 海阔天空 光辉岁月 "
        "夜空中最亮的星 追梦赤子心 春天里 飞得更高 怒放的生命 "
        "后来 遇见 勇气 隐形的翅膀 月亮代表我的心 甜蜜蜜 童年 朋友 再见 "
        "吻别 死了都要爱 离歌 喜欢你 真的爱你 千千阙歌 "
        "芒种 错位时空 踏山河 少年 半生雪 下山 盗将行 "
        "小半 走马 易燃易爆炸 奇妙能力歌 年少有为 演员 丑八怪 暧昧 "
        "刚好 方圆几里 天外来物 起风了 赤伶 牵丝戏 锦鲤抄 "
        # ── Music genres & app terms ──
        "民谣 摇滚 流行 说唱 古风 轻音乐 纯音乐 电音 爵士 嘻哈 "
        "音乐 歌曲 歌手 专辑 歌单 播放列表 推荐 热门 新歌 热歌 经典老歌 "
        "网易云 收藏这首歌 加入收藏 "
        # ── Common conversational glue (high-frequency, often misrecognized) ──
        "嗯 好的 明白了 对的 不对 谢谢 你好 再见 帮我 我想 我要 能不能 "
    )

    def _load_model(self):
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(
                self._model_size,
                device=self._device,
                compute_type=self._compute_type,
            )
            logger.info("faster-whisper model loaded (size=%s)", self._model_size)
            return self._model
        except Exception:
            if not self._fallback:
                raise
            logger.warning("faster-whisper failed, will use Google STT fallback")
            return None

    def transcribe_file(self, path, language=None):
        """Transcribe an audio file. Supports WAV, MP3, M4A, etc."""
        model = self._load_model()
        if model is not None:
            return self._transcribe_faster_whisper(model, path, language)
        return self._transcribe_google(path, language)

    def transcribe_array(self, audio, sample_rate, language=None):
        """Transcribe a numpy audio array (float32, shape (samples,) or (samples, channels))."""
        if audio.ndim == 2:
            audio = audio.mean(axis=1)
        audio = audio.astype(np.float32)
        peak = np.abs(audio).max()
        if peak > 0:
            audio = audio / peak * 0.9

        model = self._load_model()
        if model is not None:
            return self._transcribe_faster_whisper(model, (audio, sample_rate), language)
        return self._transcribe_google(audio, sample_rate, language)

    def _transcribe_faster_whisper(self, model, audio, language):
        if isinstance(audio, tuple):
            audio_array, sample_rate = audio
        else:
            audio_array, sample_rate = audio, None

        segments, info = model.transcribe(
            audio_array,
            language=language,
            beam_size=1,
            best_of=1,
            vad_filter=True,
            vad_parameters={
                "threshold": 0.35,
                "min_speech_duration_ms": 200,
                "min_silence_duration_ms": 400,
                "speech_pad_ms": 400,
            },
            hotwords=self._HOTWORDS,
            temperature=0.0,
            compression_ratio_threshold=2.4,
            log_prob_threshold=-0.8,
            no_speech_threshold=0.5,
            condition_on_previous_text=False,
            prefix=None,
            without_timestamps=True,
        )
        text = " ".join(seg.text.strip() for seg in segments)
        logger.info("Transcribed (%s): %s", info.language, text[:80])
        return text

    def _transcribe_google(self, audio, sample_rate, language):
        import io
        import speech_recognition as sr
        from scipy.io import wavfile

        if isinstance(audio, str):
            # File path
            recognizer = sr.Recognizer()
            with sr.AudioFile(audio) as source:
                audio_data = recognizer.record(source)
        else:
            buf = io.BytesIO()
            wavfile.write(buf, sample_rate, audio.astype(np.float32))
            buf.seek(0)
            recognizer = sr.Recognizer()
            with sr.AudioFile(buf) as source:
                audio_data = recognizer.record(source)

        lang_map = {"zh": "zh-CN", "en": "en-US"}
        lang = lang_map.get(language, "zh-CN")
        try:
            return recognizer.recognize_google(audio_data, language=lang)
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as e:
            raise RuntimeError(f"Google STT request failed: {e}")

    @property
    def available_languages(self):
        return ["zh", "en", "auto"]
