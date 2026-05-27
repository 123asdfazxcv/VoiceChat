import asyncio
import concurrent.futures
import logging
import os
import re
import tempfile

logger = logging.getLogger(__name__)

# Default voice: Xiaoxiao (female, warm, best for assistant)
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
# Fallback for English
EN_VOICE = "en-US-JennyNeural"

# TTS engine: "piper" (local, needs model), "edge" (online, best Chinese quality),
# "local" (Windows SAPI5, fastest but low quality)
TTS_ENGINE = "edge"


def _run_async(coro):
    """Safely run a coroutine, handling case where event loop is already running."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()

def _has_cjk(text):
    """Check if text contains CJK characters."""
    for ch in text:
        cp = ord(ch)
        if (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or
                0x20000 <= cp <= 0x2A6DF or 0xF900 <= cp <= 0xFAFF):
            return True
    return False


def synthesize(text, voice=None, output_path=None, rate="+10%"):
    """
    Synthesize text to speech.

    Returns path to generated PCM WAV file.
    Uses the engine specified by TTS_ENGINE.
    """
    if TTS_ENGINE == "piper":
        return synthesize_piper(text, output_path=output_path)
    elif TTS_ENGINE == "local":
        return synthesize_local(text, output_path=output_path)

    # "edge" — online, highest quality

    import edge_tts

    text = text.strip()
    if not text:
        return None

    if voice is None:
        voice = DEFAULT_VOICE if _has_cjk(text) else EN_VOICE

    if output_path is None:
        fd, output_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)

    communicate = edge_tts.Communicate(text, voice, rate=rate)

    async def _run():
        await communicate.save(output_path)

    try:
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(_run())
        finally:
            loop.close()
    except Exception as e:
        logger.error("edge-tts synthesis failed: %s", e)
        return None

    return output_path


def synthesize_local(text, output_path=None):
    """Synthesize using local Windows SAPI5 TTS (pyttsx3). Fast, no network."""
    import tempfile

    text = text.strip()
    if not text:
        return None

    try:
        import pythoncom
        pythoncom.CoInitialize()
        try:
            import pyttsx3
            engine = pyttsx3.init()

            # Select Chinese voice if available
            voices = engine.getProperty('voices')
            for v in voices:
                if 'zh' in v.id.lower() or 'chinese' in v.id.lower():
                    engine.setProperty('voice', v.id)
                    break

            if output_path is None:
                fd, output_path = tempfile.mkstemp(suffix=".wav")
                os.close(fd)

            engine.save_to_file(text, output_path)
            engine.runAndWait()

            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return output_path
        finally:
            pythoncom.CoUninitialize()
    except Exception as e:
        logger.error("Local TTS failed: %s", e)
    return None


_piper_voice = None
_PIPER_MODEL_PATH = os.path.expanduser("~/.piper_voices/zh_CN-xiao_ya-medium.onnx")


def _get_piper_voice():
    """Load and cache the Piper voice model."""
    global _piper_voice
    if _piper_voice is not None:
        return _piper_voice
    if not os.path.exists(_PIPER_MODEL_PATH):
        logger.error("Piper model not found: %s", _PIPER_MODEL_PATH)
        return None
    import piper
    _piper_voice = piper.PiperVoice.load(_PIPER_MODEL_PATH)
    return _piper_voice


def synthesize_piper(text, output_path=None):
    """Synthesize using Piper neural TTS (local, high quality, fast)."""
    import wave

    text = text.strip()
    if not text:
        return None

    try:
        voice = _get_piper_voice()
        if voice is None:
            return None

        chunks = list(voice.synthesize(text))
        if not chunks:
            return None

        if output_path is None:
            fd, output_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)

        with wave.open(output_path, "wb") as wav_file:
            wav_file.setframerate(voice.config.sample_rate)
            wav_file.setsampwidth(2)  # 16-bit PCM
            wav_file.setnchannels(1)  # mono
            for chunk in chunks:
                wav_file.writeframes(chunk.audio_int16_bytes)

        return output_path
    except Exception as e:
        logger.error("Piper TTS failed: %s", e)
        return None


def list_voices():
    """List available edge-tts voices."""
    import edge_tts

    async def _list():
        voices = await edge_tts.list_voices()
        return voices

    voices = _run_async(_list())
    for v in voices:
        lang = v["Locale"]
        name = v["ShortName"]
        gender = v.get("Gender", "")
        if "zh-CN" in lang or "en-US" in lang:
            print(f"  {name:40s} {lang:10s} {gender}")


def split_sentences(text):
    """Split text into sentences for incremental TTS."""
    parts = re.split(r"([。！？.!?\n])", text)
    sentences = []
    buf = ""
    for p in parts:
        buf += p
        if re.match(r"[。！？.!?\n]$", p):
            sentences.append(buf.strip())
            buf = ""
    if buf.strip():
        sentences.append(buf.strip())
    return [s for s in sentences if s]


def clean_for_tts(text):
    """Lightly clean text for speech — only remove formatting symbols, keep all words."""
    import re
    # Markdown bold/italic: keep the words, drop the ** and *
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # Markdown links: keep link text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    # Inline code: keep the code text
    text = re.sub(r'`([^`]+)`', r'\1', text)
    # Code blocks: remove
    text = re.sub(r'```[\s\S]*?```', '', text)
    # Markdown headers: remove # prefix
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Horizontal rules
    text = re.sub(r'^[-*_]{3,}\s*$', '', text, flags=re.MULTILINE)
    # Squash extra whitespace but keep sentence breaks
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text.strip()


def synthesize_all(text, voice=None, rate="+10%"):
    """Synthesize text, falling back to offline TTS if edge-tts fails."""
    if not text or not text.strip():
        return None
    clean = clean_for_tts(text)
    if not clean:
        return None

    # Try edge-tts first (best quality)
    result = synthesize(clean, voice=voice, rate=rate)
    if result:
        return result

    # Fall back to offline Windows TTS
    logger.warning("edge-tts failed, trying offline TTS")
    return synthesize_local(clean)


def synthesize_stream(text, voice=None, rate="+10%"):
    """
    Split text into sentences and synthesize each one separately.
    Returns a list of (sentence_text, wav_path) tuples.
    This enables streaming playback — first sentence plays while later
    sentences are still being synthesized.
    """
    import edge_tts

    if not text or not text.strip():
        return []
    clean = clean_for_tts(text)
    if not clean:
        return []

    sentences = split_sentences(clean)
    if not sentences:
        return []

    if voice is None:
        voice = DEFAULT_VOICE if _has_cjk(clean) else EN_VOICE

    results = []
    for sentence in sentences:
        if not sentence.strip():
            continue
        wav_path = synthesize(sentence, voice=voice, rate=rate)
        if wav_path:
            results.append((sentence, wav_path))
        else:
            # Try offline fallback for this sentence
            fallback = synthesize_local(sentence)
            if fallback:
                results.append((sentence, fallback))

    return results


async def _synthesize_async(text, voice, rate, output_path):
    """Async helper — reused for streaming with connection keep-alive."""
    import edge_tts
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(output_path)


def synthesize_stream_batch(sentences, voice=None, rate="+10%"):
    """
    Synthesize multiple sentences.
    - edge-tts: concurrent async batch (~2-3x faster)
    - piper/local: sequential (already fast, no network)
    Returns list of (sentence_text, wav_path).
    """
    import tempfile

    if TTS_ENGINE == "edge":
        # Use async batch for edge-tts
        import edge_tts

        if voice is None:
            voice = DEFAULT_VOICE

        async def _batch():
            tasks = []
            paths = []
            for sentence in sentences:
                if not sentence.strip():
                    continue
                fd, path = tempfile.mkstemp(suffix=".wav")
                os.close(fd)
                paths.append((sentence, path))
                tasks.append(_synthesize_async(sentence, voice, rate, path))
            await asyncio.gather(*tasks, return_exceptions=True)
            results = []
            for (sentence, path) in paths:
                if os.path.exists(path) and os.path.getsize(path) > 0:
                    results.append((sentence, path))
            return results

        try:
            return _run_async(_batch())
        except Exception as e:
            logger.error("Batch TTS failed: %s", e)

    # Piper / local: sequential synthesis (fast enough without batching)
    results = []
    for sentence in sentences:
        if not sentence.strip():
            continue
        wav_path = synthesize(sentence, voice=voice, rate=rate)
        if wav_path:
            results.append((sentence, wav_path))
    return results


