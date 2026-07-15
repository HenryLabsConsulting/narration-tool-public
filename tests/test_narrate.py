"""Tests for narrate.chunk_text — regression coverage for B55.

B55: a single sentence/segment (a run of text between [.!?]+whitespace
boundaries) that itself exceeds max_chars used to be emitted as one
oversized chunk instead of being hard-split, which guarantees a 400 from
the ElevenLabs API on punctuation-free input (e.g. long bullet lists).
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from narrate import chunk_text  # noqa: E402


def _assert_all_chunks_within_limit(chunks, max_chars):
    assert chunks, "chunk_text returned no chunks"
    for chunk in chunks:
        assert len(chunk) <= max_chars, (
            f"chunk of length {len(chunk)} exceeds max_chars={max_chars}: "
            f"{chunk[:80]!r}..."
        )


def test_normal_punctuated_prose_chunks_unchanged():
    """Well-formed prose should still accumulate sentences into chunks
    the same way it always has (no chunk exceeds max_chars, and short
    prose doesn't get needlessly split)."""
    text = "This is a sentence. " * 5
    max_chars = 60
    chunks = chunk_text(text.strip(), max_chars=max_chars)
    _assert_all_chunks_within_limit(chunks, max_chars)
    # Reassembling the chunks should reproduce all the sentences (modulo
    # whitespace normalization from strip/join).
    rejoined = " ".join(chunks)
    for sentence in re.findall(r"[^.]+\.", text):
        assert sentence.strip() in rejoined


def test_punctuation_free_bullet_list_is_hard_split():
    """Reproduces the reported B55 case: a long punctuation-free bullet
    list strips down to one giant 'sentence' with no [.!?] boundaries.
    Every emitted chunk must still respect max_chars."""
    items = [f"Checklist item number {i} needs review" for i in range(300)]
    text = "\n".join(items)  # no terminal punctuation anywhere
    max_chars = 4500

    # Sanity check this reproduces the pathological shape from the bug
    # report: a single run with no sentence boundaries, well over max_chars.
    assert len(text) > max_chars
    assert re.split(r"(?<=[.!?])\s+", text) == [text]

    chunks = chunk_text(text, max_chars=max_chars)
    _assert_all_chunks_within_limit(chunks, max_chars)

    # No content should be silently dropped.
    assert "".join(chunks).replace(" ", "").replace("\n", "") == text.replace(
        " ", ""
    ).replace("\n", "")


def test_single_token_longer_than_max_chars_is_hard_cut():
    """A pathological single 'word' longer than max_chars (no whitespace
    at all) must still be split, even without a whitespace boundary to
    split on."""
    max_chars = 100
    text = "x" * 350  # one giant token, no spaces, no punctuation
    chunks = chunk_text(text, max_chars=max_chars)
    _assert_all_chunks_within_limit(chunks, max_chars)
    assert "".join(chunks) == text


def test_default_chunk_size_matches_elevenlabs_limit():
    """CHUNK_SIZE should stay comfortably under ElevenLabs' documented
    ~5000 char hard limit."""
    from narrate import CHUNK_SIZE

    assert CHUNK_SIZE <= 5000
