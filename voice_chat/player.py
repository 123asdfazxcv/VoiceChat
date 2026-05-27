import logging
import os
import tempfile
import threading
import urllib.request

import numpy as np
import requests
import sounddevice as sd
import soundfile as sf

logger = logging.getLogger(__name__)


class AudioPlayer:
    """Plays WAV/MP3/M4A files with interrupt support. Uses ffmpeg for decoding."""

    def __init__(self):
        self._stop_event = threading.Event()
        self._cached_data = None  # (data, sr) for instant volume-changed replay
        self._vol = 1.0  # current volume, read by streaming callback

    def play_wav(self, path, interrupt_check=None, volume=1.0):
        """Play a WAV file via sounddevice. Blocking. interrupt_check() called periodically."""
        if not path or not os.path.exists(path):
            return True

        data, sr = sf.read(path, dtype="float32", always_2d=False)
        return self._play_array(data, sr, interrupt_check, volume)

    def play_url(self, url, interrupt_check=None, volume=1.0, seek=0):
        """Download audio URL, decode to PCM via ffmpeg, then play."""
        import subprocess

        # Download to temp file
        fd, raw_path = tempfile.mkstemp()
        os.close(fd)
        wav_path = raw_path + ".wav"
        try:
            resp = requests.get(url, timeout=60, stream=True,
                                headers={"Referer": "https://www.bilibili.com/"})
            resp.raise_for_status()
            with open(raw_path, "wb") as f:
                for chunk in resp.iter_content(65536):
                    f.write(chunk)
            if os.path.getsize(raw_path) < 1000:
                return False

            # Decode to WAV with ffmpeg (handles MP3/M4A/AAC/etc)
            try:
                from imageio_ffmpeg import get_ffmpeg_exe
                ffmpeg = get_ffmpeg_exe()
            except ImportError:
                ffmpeg = "ffmpeg"
            proc = subprocess.run(
                [ffmpeg, "-y", "-loglevel", "error",
                 "-i", raw_path, "-ac", "1", "-ar", "44100", "-f", "wav", wav_path],
                capture_output=True, text=True, timeout=30,
            )
            if proc.returncode != 0 or os.path.getsize(wav_path) < 1000:
                logger.error("ffmpeg decode failed: %s", proc.stderr[:200])
                return False

            data, sr = sf.read(wav_path, dtype="float32", always_2d=False)
            self._cached_data = (data.copy(), sr)
            if seek > 0:
                start = int(seek * sr)
                data = data[start:]
            return self._play_array(data, sr, interrupt_check, volume)
        except Exception as e:
            logger.error("play_url error: %s", e)
            return False
        finally:
            for p in (raw_path, wav_path):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    def replay_cached(self, interrupt_check=None, volume=1.0, seek=0):
        """Replay from cached audio data with new volume. Instant — no re-download."""
        if self._cached_data is None:
            return False
        self._stop_event.clear()
        data, sr = self._cached_data
        start = int(seek * sr)
        if start < len(data):
            return self._play_array(data[start:], sr, interrupt_check, volume)
        return True

    def set_volume(self, vol):
        """Update volume during playback (0.0 - 1.0). Takes effect instantly."""
        self._vol = vol

    def _play_array(self, data, sr, interrupt_check, volume=1.0):
        """Play audio via OutputStream with per-chunk volume for smooth changes."""
        if data.ndim == 2:
            data = data.mean(axis=1)
        data = data.astype(np.float32)
        self._vol = volume
        self._stop_event.clear()

        pos = [0]
        data_len = len(data)
        blocksize = int(sr * 0.05)

        def callback(outdata, _frames, _time, _status):
            if self._stop_event.is_set():
                raise sd.CallbackStop()
            if interrupt_check and interrupt_check():
                raise sd.CallbackStop()
            end = min(pos[0] + blocksize, data_len)
            chunk = data[pos[0]:end]
            vol = self._vol
            if len(chunk) > 0:
                outdata[:len(chunk), 0] = np.clip(chunk * vol, -1.0, 1.0)
            if len(chunk) < blocksize:
                outdata[len(chunk):, 0] = 0
                raise sd.CallbackStop()
            pos[0] = end

        try:
            with sd.OutputStream(samplerate=sr, channels=1, callback=callback,
                                 blocksize=blocksize, dtype=np.float32):
                self._stop_event.wait()
            return True
        except sd.CallbackStop:
            return True
        except Exception as e:
            logger.error("playback error: %s", e)
            return False

    def stop(self):
        sd.stop()
        self._stop_event.set()


_player = AudioPlayer()


def play_wav(path, interrupt_check=None, volume=1.0):
    """Play a WAV file.

    edge-tts outputs MP3-compressed WAV which winsound can't play directly.
    We convert to PCM WAV first, then play via winsound (Windows native, most
    reliable output device routing). Falls back to sounddevice if needed.
    """
    if not path or not os.path.exists(path):
        return True

    # Convert MP3-in-WAV to PCM WAV for winsound compatibility
    pcm_path = _ensure_pcm_wav(path)
    play_path = pcm_path if pcm_path else path

    try:
        if os.name == "nt":
            result = _play_wav_winsound(play_path, interrupt_check)
            if result:
                return True
    except Exception:
        pass
    finally:
        if pcm_path and pcm_path != path:
            try:
                os.unlink(pcm_path)
            except OSError:
                pass

    # Fallback: sounddevice (soundfile handles MP3 decoding natively)
    return _player.play_wav(path, interrupt_check=interrupt_check, volume=volume)


def _ensure_pcm_wav(path):
    """Convert audio to PCM WAV via ffmpeg if not already PCM.

    Returns path to PCM WAV (same as input if already PCM, or new temp file).
    Returns None if conversion fails.
    """
    try:
        info = sf.info(path)
        if info.subtype == "PCM_16":
            return path
    except Exception:
        return None

    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
    except ImportError:
        return None

    fd, pcm_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)

    import subprocess
    try:
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", path,
             "-acodec", "pcm_s16le", "-ar", "24000", "-ac", "1", pcm_path],
            check=True, timeout=15, capture_output=True,
        )
        if os.path.exists(pcm_path) and os.path.getsize(pcm_path) > 1000:
            return pcm_path
    except Exception:
        pass

    try:
        os.unlink(pcm_path)
    except OSError:
        pass
    return None


def _play_wav_winsound(path, interrupt_check=None):
    """Play PCM WAV using Windows winsound. Runs in thread for interrupt support."""
    import winsound

    stopped = threading.Event()

    def _play():
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME)
        except Exception:
            pass
        stopped.set()

    t = threading.Thread(target=_play, daemon=True)
    t.start()

    while not stopped.is_set():
        if interrupt_check and interrupt_check():
            winsound.PlaySound(None, winsound.SND_ASYNC)
            return False
        stopped.wait(0.2)

    return True


def play_url(url, interrupt_check=None, volume=1.0, seek=0):
    return _player.play_url(url, interrupt_check=interrupt_check, volume=volume, seek=seek)


def stop_playback():
    _player.stop()


def set_volume(vol):
    """Update output volume in real time (0.0 - 1.0). No restart needed."""
    _player.set_volume(vol)


def replay_cached(interrupt_check=None, volume=1.0, seek=0):
    return _player.replay_cached(interrupt_check=interrupt_check, volume=volume, seek=seek)
