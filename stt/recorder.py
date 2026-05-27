import logging
import threading
import numpy as np

logger = logging.getLogger(__name__)


class MicrophoneRecorder:
    """Record audio from microphone using sounddevice."""

    def __init__(self, sample_rate=16000, device=None):
        self._sample_rate = sample_rate
        self._device = device

    def record(self, duration=None):
        """Record audio. Press Enter to stop if duration is None."""
        import sounddevice as sd

        if duration is not None:
            audio = sd.rec(
                int(duration * self._sample_rate),
                samplerate=self._sample_rate,
                channels=1,
                device=self._device,
                dtype="float32",
            )
            sd.wait()
            return audio.flatten(), self._sample_rate

        # Interactive mode: record until Enter
        frames = []
        stop_event = threading.Event()

        def callback(indata, _frames, _time, _status):
            frames.append(indata.copy())

        def wait_for_enter():
            input()
            stop_event.set()

        input_thread = threading.Thread(target=wait_for_enter, daemon=True)
        input_thread.start()

        print("Recording... Press Enter to stop.", flush=True)
        with sd.InputStream(
            samplerate=self._sample_rate,
            channels=1,
            device=self._device,
            dtype="float32",
            callback=callback,
        ):
            stop_event.wait()

        if not frames:
            return np.array([], dtype=np.float32), self._sample_rate

        audio = np.concatenate(frames, axis=0).flatten()
        duration_sec = len(audio) / self._sample_rate
        print(f"Recorded {duration_sec:.1f}s", flush=True)
        return audio, self._sample_rate

    def list_devices(self):
        """List available audio input devices."""
        import sounddevice as sd
        devices = []
        for i, dev in enumerate(sd.query_devices()):
            if dev["max_input_channels"] > 0:
                devices.append({
                    "index": i,
                    "name": dev["name"],
                    "channels": dev["max_input_channels"],
                    "default_samplerate": dev["default_samplerate"],
                })
        return devices
