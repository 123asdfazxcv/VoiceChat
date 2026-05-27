# Voice Reply & STT Accuracy Improvement — Design

Date: 2026-05-23

## Problem

1. **TTS silent in GUI:** AI text responses display in chat bubbles but no audio plays.
2. **STT Chinese accuracy low:** Speech-to-text recognition quality for Chinese is poor with external headset mic.

## Root Cause Analysis

### TTS Silent

`worker.py:_process_response` runs TTS + playback in a `threading.Thread`. Two failures compound:

1. `edge-tts` may fail due to network conditions (firewall in China), returning None.
2. Fallback `_synthesize_offline` uses pyttsx3 (Windows SAPI5 COM). Python `threading.Thread` does not call `CoInitialize()`, so COM calls fail silently.
3. Neither failure is surfaced to the GUI — only written to logger.

### STT Accuracy

1. `_load_transcriber` sets `CT2_FORCE_CPU=1`, preventing GPU usage.
2. On CPU, medium model may be too slow, falling back to small/tiny — poor Chinese quality.
3. VAD noise floor is fixed, not calibrated to the user's actual mic environment.

## Design

### TTS Fix (3 changes)

**File: `voice_chat/tts.py`**

1. `_synthesize_offline()`: Wrap pyttsx3 calls with `pythoncom.CoInitialize()` / `CoUninitialize()` for COM thread safety.

2. `synthesize()`: Replace `asyncio.run(_run())` with manual event loop creation (`asyncio.new_event_loop()` + `loop.run_until_complete()`) to avoid thread-pool conflicts on Windows.

**File: `voice_chat/gui/worker.py`**

3. `speak()` inner function: When `synthesize_all()` returns None, emit the error via `self.error_occurred.emit(...)` so the user sees a specific error message in the GUI chat panel.

### STT Accuracy (3 changes)

**File: `voice_chat/gui/worker.py` — `_load_transcriber()`**

1. Remove `CT2_FORCE_CPU=1`. Detect CUDA availability:
   - GPU available: load medium model with float16 on GPU
   - GPU unavailable: load medium model with int8 on CPU
   - Only fall back to small if medium completely fails to load.

**File: `voice_chat/vad.py` — `VoiceActivityDetector`**

2. Add `calibrate(audio_samples)` method: sample ~2 seconds of ambient audio, compute median RMS energy, set noise floor to `median * 1.6` (clamped to min threshold). This adapts VAD sensitivity to the actual microphone and environment.

**File: `voice_chat/gui/worker.py` — main loop**

3. Before entering the VAD listen loop, record 2 seconds of silence, call `vad.calibrate(audio)` to set the noise floor automatically.

## Files Changed

| File | Change |
|---|---|
| `voice_chat/tts.py` | COM init for offline TTS; thread-safe asyncio loop |
| `voice_chat/gui/worker.py` | GPU support; medium model priority; VAD calibration; error reporting |
| `voice_chat/vad.py` | `calibrate()` method |

## Verification

- **TTS:** Launch GUI, send a text message. AI response should play audio. If edge-tts fails, pyttsx3 fallback should produce local Windows TTS voice. Errors shown in chat.
- **STT:** Record Chinese speech. Recognition accuracy should noticeably improve. Check that medium model loads (GPU or CPU int8).
