"""
Narration Tool — Markdown to Speech
Converts .md / .txt files to spoken audio via ElevenLabs TTS.

Usage:
    python narrate.py input.md -o output.mp3
    python narrate.py input.txt -o output.wav -v <voice_id>
"""

import argparse
import os
import re
import sys
from io import BytesIO
from pathlib import Path

import requests
from dotenv import load_dotenv
from pydub import AudioSegment

load_dotenv()

API_KEY = os.getenv("ELEVENLABS_API_KEY")
BASE_URL = "https://api.elevenlabs.io/v1"

# Default voice - ElevenLabs "George" (warm British narrator)
# Browse voices at https://elevenlabs.io/voice-library
# Replace with any voice ID from your ElevenLabs account
DEFAULT_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"

# Max characters per API request (ElevenLabs limit is 5000)
CHUNK_SIZE = 4500


def strip_markdown(text: str) -> str:
    """Remove markdown syntax, keeping readable prose."""
    # Remove YAML front matter
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.DOTALL)
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Remove images
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    # Convert links to just their text
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Remove headers (keep the text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    # Remove bold/italic markers
    text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)
    text = re.sub(r"_{1,3}([^_]+)_{1,3}", r"\1", text)
    # Remove strikethrough
    text = re.sub(r"~~([^~]+)~~", r"\1", text)
    # Remove code blocks
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    # Remove inline code
    text = re.sub(r"`([^`]+)`", r"\1", text)
    # Remove blockquotes
    text = re.sub(r"^>\s+", "", text, flags=re.MULTILINE)
    # Remove horizontal rules
    text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    # Convert bullet points to sentences
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
    # Convert numbered lists
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)
    # Remove pipe tables (full lines with |)
    text = re.sub(r"^\|.*\|$", "", text, flags=re.MULTILINE)
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _hard_wrap(segment: str, max_chars: int) -> list[str]:
    """Force-split a single oversized segment into pieces <= max_chars.

    Splits at the last whitespace at-or-before the max_chars boundary so
    words stay intact. Falls back to a hard character cut if a single
    token (no whitespace) is itself longer than max_chars.
    """
    pieces = []
    remaining = segment
    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        split_at = None
        for match in re.finditer(r"\s", window):
            split_at = match.start()
        if split_at is not None:
            pieces.append(remaining[:split_at].rstrip())
            remaining = remaining[split_at:].lstrip()
        else:
            # No whitespace to split on - hard-cut the oversized token.
            pieces.append(remaining[:max_chars])
            remaining = remaining[max_chars:]
    if remaining:
        pieces.append(remaining)
    return pieces


def chunk_text(text: str, max_chars: int = CHUNK_SIZE) -> list[str]:
    """Split text into chunks at sentence boundaries.

    Sentences (or sentence-less runs of text, e.g. punctuation-free bullet
    lists) that individually exceed max_chars are force-split on whitespace
    so no returned chunk ever exceeds max_chars.
    """
    if len(text) <= max_chars:
        return [text]

    chunks = []
    current = ""

    # Split on sentence endings
    sentences = re.split(r"(?<=[.!?])\s+", text)

    for sentence in sentences:
        if len(sentence) > max_chars:
            # This single sentence/segment is itself too big for one chunk.
            # Flush whatever's pending, then hard-wrap the oversized piece.
            if current:
                chunks.append(current.strip())
            pieces = _hard_wrap(sentence, max_chars)
            # All but the last piece are full chunks; keep the last as the
            # accumulator so it can still merge with what follows.
            chunks.extend(pieces[:-1])
            current = pieces[-1]
        elif len(current) + len(sentence) + 1 > max_chars:
            if current:
                chunks.append(current.strip())
            current = sentence
        else:
            current = f"{current} {sentence}" if current else sentence

    if current:
        chunks.append(current.strip())

    return chunks


def synthesize_speech(text: str, voice_id: str, model_id: str = "eleven_multilingual_v2") -> bytes:
    """Call ElevenLabs TTS API and return audio bytes."""
    url = f"{BASE_URL}/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.6,
            "similarity_boost": 0.75,
            "style": 0.3,
        },
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code != 200:
        print(f"API error {response.status_code}: {response.text}", file=sys.stderr)
        sys.exit(1)

    return response.content


def read_input_text(input_file: Path) -> str:
    """Read a file as text, falling back gracefully when it is not valid UTF-8.

    Files saved from Word or other Windows apps are often cp1252-encoded.
    Rather than crashing with a raw UnicodeDecodeError, emit a clear warning
    and substitute the replacement character for any undecodable bytes.
    """
    try:
        return input_file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(
            f"Warning: {input_file.name} is not valid UTF-8 — non-UTF-8 characters "
            "have been replaced. Re-save the file as UTF-8 for best results.",
            file=sys.stderr,
        )
        return input_file.read_text(encoding="utf-8", errors="replace")


def narrate(input_path: str, output_path: str, voice_id: str = DEFAULT_VOICE_ID):
    """Main pipeline: read file -> strip markdown -> chunk -> TTS -> save audio."""
    if not API_KEY:
        print("Error: ELEVENLABS_API_KEY not found in .env file", file=sys.stderr)
        print("Copy .env.example to .env and add your key.", file=sys.stderr)
        sys.exit(1)

    # Read input
    input_file = Path(input_path)
    if not input_file.exists():
        print(f"Error: {input_path} not found", file=sys.stderr)
        sys.exit(1)

    text = read_input_text(input_file)

    # Strip markdown if .md file
    if input_file.suffix == ".md":
        text = strip_markdown(text)

    if not text.strip():
        print("Error: no text content after processing", file=sys.stderr)
        sys.exit(1)

    char_count = len(text)
    print(f"Input: {input_file.name} ({char_count:,} characters)")

    # Chunk text
    chunks = chunk_text(text)
    print(f"Processing {len(chunks)} chunk(s)...")

    # Synthesize each chunk
    audio_segments = []
    for i, chunk in enumerate(chunks, 1):
        print(f"  [{i}/{len(chunks)}] Synthesizing ({len(chunk):,} chars)...")
        audio_bytes = synthesize_speech(chunk, voice_id)
        segment = AudioSegment.from_mp3(BytesIO(audio_bytes))
        audio_segments.append(segment)

    # Concatenate all segments
    combined = audio_segments[0]
    for segment in audio_segments[1:]:
        # Add a small pause between chunks
        combined += AudioSegment.silent(duration=500) + segment

    # Export
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    SUPPORTED_EXTS = {".mp3", ".wav"}
    if output_file.suffix.lower() not in SUPPORTED_EXTS:
        print(
            f"Warning: output extension '{output_file.suffix}' is not supported. "
            "Use .mp3 or .wav — defaulting to mp3 encoding.",
            file=sys.stderr,
        )
    fmt = "wav" if output_file.suffix.lower() == ".wav" else "mp3"
    combined.export(str(output_file), format=fmt)

    duration_sec = len(combined) / 1000
    minutes = int(duration_sec // 60)
    seconds = int(duration_sec % 60)

    print(f"Output: {output_file} ({minutes}m {seconds}s)")
    print(f"Credits used: ~{char_count:,} characters")


def main():
    parser = argparse.ArgumentParser(description="Convert text/markdown files to narrated audio")
    parser.add_argument("input", help="Path to .md or .txt file")
    parser.add_argument("-o", "--output", default="output.mp3", help="Output file path (.mp3 or .wav)")
    parser.add_argument("-v", "--voice", default=DEFAULT_VOICE_ID, help="ElevenLabs voice ID")
    args = parser.parse_args()

    narrate(args.input, args.output, args.voice)


if __name__ == "__main__":
    main()
