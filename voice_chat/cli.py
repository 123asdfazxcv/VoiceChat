#!/usr/bin/env python3
"""Voice Chat with Claude — continuous speech conversation loop."""

import argparse
import os
import signal
import sys
import threading
import time

import numpy as np
import sounddevice as sd

# Ensure parent tools dir is on path for stt import
_tools_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _tools_dir not in sys.path:
    sys.path.insert(0, _tools_dir)


def main():
    parser = argparse.ArgumentParser(description="Voice Chat with Claude")
    parser.add_argument("--model", default=None,
                        help="LLM model (auto-detect from API key)")
    parser.add_argument("--voice", default=None,
                        help="edge-tts voice (default: auto-detect zh/en)")
    parser.add_argument("--list-voices", action="store_true",
                        help="List available TTS voices and exit")
    parser.add_argument("--device", type=int, default=None,
                        help="Microphone device index")
    parser.add_argument("--list-devices", action="store_true",
                        help="List available microphones and exit")
    parser.add_argument("--rate", default="+10%",
                        help="TTS speech rate")
    args = parser.parse_args()

    if args.list_voices:
        from voice_chat.tts import list_voices
        list_voices()
        return

    if args.list_devices:
        from stt import MicrophoneRecorder
        r = MicrophoneRecorder()
        for d in r.list_devices():
            print(f"[{d['index']}] {d['name']} ({d['channels']}ch)")
        return

    # Late imports (avoid slow import for --help / --list-*)
    from stt import Transcriber
    from voice_chat import VoiceActivityDetector, ChatManager, synthesize, play_wav
    from voice_chat.tts import split_sentences
    from voice_chat.player import stop_playback

    print("=" * 50)
    print("Voice Chat with")
    chat = ChatManager(model=args.model)
    print(f"Backend: {chat.backend}, Model: {chat._model}")
    print("Speak naturally. Ctrl+C once to interrupt TTS.")
    print("Ctrl+C twice to exit. Or say 'quit' / '退出'.")
    print("Loading STT model...", flush=True)

    transcriber = Transcriber()
    vad = VoiceActivityDetector()

    # Warm up STT model
    transcriber._load_model()
    print("Ready! Listening...\n", flush=True)

    double_ctrl_c = [0]  # timestamp of last Ctrl+C

    def on_ctrl_c(signum, frame):
        now = time.time()
        if now - double_ctrl_c[0] < 1.0:
            print("\nGoodbye!")
            sys.exit(0)
        double_ctrl_c[0] = now
        print("\n[Interrupted — listening again...]\n", flush=True)
        stop_playback()

    original_handler = None
    try:
        original_handler = signal.signal(signal.SIGINT, on_ctrl_c)
    except ValueError:
        pass  # not in main thread

    sample_rate = 16000
    block_size = 480  # 30ms at 16kHz

    try:
        while True:
            double_ctrl_c[0] = 0  # reset

            # Phase 1+2: VAD + Recording
            frames = []
            speaking = False
            voiced_run = 0
            silence_run = 0
            pre_buffer = []
            frame_count = 0
            max_frames = int(30 * sample_rate / block_size)

            def vad_callback(indata, _frames, _time, _status):
                nonlocal speaking, voiced_run, silence_run, frame_count

                frame_float = indata.flatten().astype(np.float32)
                has_speech = vad.is_speech(frame_float)
                frame_count += 1

                if has_speech:
                    voiced_run += 1
                    silence_run = 0
                else:
                    voiced_run = 0

                if not speaking:
                    pre_buffer.append(indata.copy())
                    if len(pre_buffer) > 3:
                        pre_buffer.pop(0)
                    if voiced_run >= 3:
                        speaking = True
                        frames = list(pre_buffer[-3:])
                        voiced_run = 0
                        rec_indicator.set()  # stop waiting dots

                if speaking:
                    frames.append(indata.copy())
                    if not has_speech:
                        silence_run += 1

                if speaking and (silence_run >= 15 or frame_count >= max_frames):
                    raise sd.CallbackStop()

            stream = sd.InputStream(
                samplerate=sample_rate,
                channels=1,
                dtype="float32",
                blocksize=block_size,
                device=args.device,
                callback=vad_callback,
            )

            try:
                with stream:
                    # Show recording indicator
                    rec_indicator = threading.Event()

                    def show_dot():
                        while not rec_indicator.is_set():
                            print(".", end="", flush=True)
                            time.sleep(0.3)

                    dot_thread = threading.Thread(target=show_dot, daemon=True)
                    dot_thread.start()
                    stream.start()
            except sd.CallbackStop:
                pass

            if not frames or len(frames) < 3:
                continue

            audio = np.concatenate(frames, axis=0).flatten()
            duration = len(audio) / sample_rate
            if duration < 0.3:
                continue

            print(f" [{duration:.1f}s]", flush=True)

            # Phase 3: Transcribe
            print("Transcribing...", end=" ", flush=True)
            user_text = transcriber.transcribe_array(audio, sample_rate)

            if not user_text or not user_text.strip():
                print("(no speech detected)", flush=True)
                continue

            print(f"\n  You: {user_text}", flush=True)

            # Check exit phrases
            exit_phrases = {"quit", "exit", "退出", "再见", "拜拜"}
            if user_text.strip().lower() in exit_phrases:
                print("Goodbye!", flush=True)
                break

            # Phase 4: Claude API
            print("Claude: ", end="", flush=True)
            response = chat.chat(user_text)

            if response is None:
                print("(API error, try again)", flush=True)
                continue

            print(response, flush=True)

            # Phase 5: TTS + Playback
            sentences = split_sentences(response)
            for sentence in sentences:
                double_ctrl_c[0] = 0
                wav_path = synthesize(sentence, voice=args.voice, rate=args.rate)
                if wav_path:
                    try:
                        interrupted = not play_wav(wav_path)
                    finally:
                        try:
                            os.unlink(wav_path)
                        except OSError:
                            pass
                    if interrupted:
                        break

    except KeyboardInterrupt:
        print("\nGoodbye!")
    finally:
        if original_handler is not None:
            signal.signal(signal.SIGINT, original_handler or signal.SIG_DFL)


if __name__ == "__main__":
    main()
