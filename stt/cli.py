#!/usr/bin/env python3
"""STT CLI - speech-to-text from microphone or audio files."""

import argparse
import logging
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="Speech-to-text CLI")
    sub = parser.add_subparsers(dest="command")

    # record subcommand
    rec = sub.add_parser("record", help="Record from microphone and transcribe")
    rec.add_argument("--duration", type=float, default=None,
                     help="Recording duration in seconds (default: press Enter to stop)")
    rec.add_argument("--clipboard", action="store_true",
                     help="Copy transcript to clipboard instead of stdout")
    rec.add_argument("--language", default=None, choices=["zh", "en", "auto"],
                     help="Force language (default: auto-detect)")
    rec.add_argument("--device", type=int, default=None,
                     help="Input device index")
    rec.add_argument("--list-devices", action="store_true",
                     help="List available microphones and exit")

    # file subcommand
    fsub = sub.add_parser("file", help="Transcribe an audio file")
    fsub.add_argument("path", help="Path to audio file (WAV, MP3, M4A, etc.)")
    fsub.add_argument("--language", default=None, choices=["zh", "en", "auto"],
                      help="Force language (default: auto-detect)")
    fsub.add_argument("--output", "-o", default=None,
                      help="Write transcript to file instead of stdout")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    # Ensure package root is on path
    tools_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)

    from stt import Transcriber, MicrophoneRecorder

    if args.command == "record":
        if args.list_devices:
            rec = MicrophoneRecorder()
            for d in rec.list_devices():
                print(f"[{d['index']}] {d['name']} ({d['channels']}ch, {d['default_samplerate']}Hz)")
            return

        recorder = MicrophoneRecorder(device=args.device)
        audio, sr = recorder.record(duration=args.duration)

        if len(audio) == 0:
            print("No audio recorded.", file=sys.stderr)
            sys.exit(1)

        print("Transcribing...", file=sys.stderr, flush=True)
        transcriber = Transcriber()
        text = transcriber.transcribe_array(audio, sr, language=args.language)

        if args.clipboard:
            import pyperclip
            pyperclip.copy(text)
            print(f"Copied to clipboard ({len(text)} chars)", file=sys.stderr)
        else:
            print(text)

    elif args.command == "file":
        if not os.path.exists(args.path):
            print(f"File not found: {args.path}", file=sys.stderr)
            sys.exit(1)

        transcriber = Transcriber()
        text = transcriber.transcribe_file(args.path, language=args.language)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"Saved to {args.output} ({len(text)} chars)", file=sys.stderr)
        else:
            print(text)


if __name__ == "__main__":
    main()
