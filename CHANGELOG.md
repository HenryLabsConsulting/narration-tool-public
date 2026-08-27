# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

## [1.0.0] - 2025-07-30

### Added

- Initial release: converts `.md` / `.txt` files to spoken audio via ElevenLabs TTS
- Markdown stripping pipeline (headers, bold, links, code blocks, tables, front matter)
- Sentence-boundary chunking to stay within the ElevenLabs 5,000-character limit
- Multi-chunk concatenation with 500 ms silence between segments
- `.mp3` and `.wav` output via pydub
- `--voice` flag to select any ElevenLabs voice ID
- `sample.md` demo file ("The Keeper of Small Fires")

### Fixed

- Hard-split oversized sentences that exceeded `CHUNK_SIZE` with no punctuation boundaries (e.g. long bullet lists) — previously caused a 400 from the API
- Non-UTF-8 input files (e.g. cp1252 from Word) now produce a clear warning instead of crashing with `UnicodeDecodeError`
- README clone URL corrected to the public repository name
