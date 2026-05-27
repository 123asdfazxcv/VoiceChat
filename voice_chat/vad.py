import logging
import numpy as np

logger = logging.getLogger(__name__)


class VoiceActivityDetector:
    """Energy-based voice activity detection. Zero dependencies, works reliably."""

    def __init__(self, sample_rate=16000, start_frames=2, silence_frames=10,
                 energy_threshold=0.001, max_seconds=30):
        self._sample_rate = sample_rate
        self._frame_samples = int(sample_rate * 0.03)  # 480 samples = 30ms
        self._start_frames = start_frames      # ~90ms to trigger speech
        self._silence_frames = silence_frames  # ~540ms trailing silence
        self._energy_threshold = energy_threshold
        self._max_frames = int(max_seconds * sample_rate / self._frame_samples)
        self._noise_floor = energy_threshold

    def _rms(self, frame):
        return np.sqrt(np.mean(frame.astype(np.float64) ** 2))

    def is_speech(self, frame_float):
        energy = self._rms(frame_float)
        return energy > self._noise_floor * 1.2  # Lower multiplier = more sensitive

    def force_calibrate(self, silence_samples):
        """Manual calibration with known silence audio."""
        if len(silence_samples) > 0:
            self._noise_floor = max(
                np.median([self._rms(f) for f in silence_samples]) * 1.6,
                self._energy_threshold,
            )
            logger.debug("Calibrated noise floor: %.5f", self._noise_floor)

    def calibrate(self, audio, sample_rate=16000):
        """Auto-calibrate noise floor from ambient audio (1-2 seconds)."""
        if len(audio) == 0:
            return
        frame_len = int(sample_rate * 0.03)
        n_frames = max(1, (len(audio) - frame_len) // frame_len)
        energies = []
        for i in range(n_frames):
            frame = audio[i * frame_len:(i + 1) * frame_len]
            energies.append(self._rms(frame.astype(np.float64)))
        self._noise_floor = max(
            np.median(energies) * 1.6,
            self._energy_threshold,
        )
        logger.info("VAD calibrated: noise_floor=%.5f", self._noise_floor)


def auto_select_device():
    """Pick the best microphone device. Prefers headsets, avoids virtual devices."""
    import sounddevice as sd
    devices = sd.query_devices()
    best = None
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] == 0:
            continue
        name = dev["name"].lower()
        # Prefer real mics over virtual/monitor devices
        is_virtual = any(w in name for w in ["output", "monitor", "stereo mix", "混音", "立体声混音"])
        is_headset = any(w in name for w in ["mic", "headset", "microphone", "麦克风", "话筒"])
        if is_virtual:
            continue
        if is_headset and (best is None or best[1] < 2):
            best = (i, 3)  # headset = high priority
        elif best is None:
            best = (i, 1)
    if best:
        logger.info("Auto-selected mic device %d: %s", best[0], devices[best[0]]["name"])
        return best[0]
    return None
