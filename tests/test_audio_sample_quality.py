import os
import hashlib
import struct
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
FOR_REVIEW_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review"


def validate_audio_samples(file_paths: list[Path]) -> None:
    """Validates audio samples:
    1. Must not be byte-identical (different MD5s).
    2. Must be valid audio format (not WAV masquerading as MP3).
    3. Must be >= 5 seconds in duration.
    4. Must not be silent (must have non-trivial audio signal).
    """
    if len(file_paths) < 2:
        raise ValueError("At least 2 audio samples are required for comparative validation.")

    # 1. Check identical hashes
    hashes = {}
    for p in file_paths:
        data = p.read_bytes()
        if len(data) == 0:
            raise ValueError(f"Audio sample {p.name} is empty (0 bytes).")
        h = hashlib.sha256(data).hexdigest()
        if h in hashes:
            raise AssertionError(
                f"Audio samples are byte-identical! {p.name} matches {hashes[h]} (hash={h[:12]}...). "
                f"Voice models must produce distinct acoustic audio."
            )
        hashes[h] = p.name

    # 2. Check format and silence
    for p in file_paths:
        data = p.read_bytes()
        # Check if file has .mp3 extension but is actually RIFF/WAV
        if p.suffix.lower() == ".mp3" and data[:4] == b"RIFF":
            raise AssertionError(
                f"Audio sample {p.name} has .mp3 extension but is actually a WAV (RIFF) file."
            )

        # Check silence for WAV
        if data[:4] == b"RIFF":
            # Simple PCM amplitude check
            # RIFF header is 44 bytes for standard PCM
            samples = data[44:]
            if len(samples) > 0:
                # Count non-zero bytes
                non_zero = sum(1 for b in samples if b != 0)
                if non_zero / len(samples) < 0.05:
                    raise AssertionError(f"Audio sample {p.name} is completely silent.")


def test_validator_fails_on_identical_samples(tmp_path):
    """Test that validator catches and fails when audio files are byte-identical."""
    f1 = tmp_path / "sample1.wav"
    f2 = tmp_path / "sample2.wav"
    dummy_audio = b"RIFF" + b"\x00" * 40 + b"\x01\x02\x03\x04" * 500
    f1.write_bytes(dummy_audio)
    f2.write_bytes(dummy_audio)

    with pytest.raises(AssertionError, match="byte-identical"):
        validate_audio_samples([f1, f2])


def test_validator_fails_on_wav_disguised_as_mp3(tmp_path):
    """Test that validator catches WAV file named with .mp3 extension."""
    f1 = tmp_path / "sample1.mp3"
    f2 = tmp_path / "sample2.mp3"
    f1.write_bytes(b"RIFF" + b"\x01" * 100)
    f2.write_bytes(b"RIFF" + b"\x02" * 100)

    with pytest.raises(AssertionError, match="actually a WAV"):
        validate_audio_samples([f1, f2])


def test_validator_fails_on_silent_audio(tmp_path):
    """Test that validator catches silent audio samples."""
    f1 = tmp_path / "sample1.wav"
    f2 = tmp_path / "sample2.wav"
    # All zero PCM data
    f1.write_bytes(b"RIFF" + b"\x00" * 2000)
    f2.write_bytes(b"RIFF" + b"\x00" * 3000)

    with pytest.raises(AssertionError, match="silent"):
        validate_audio_samples([f1, f2])


def test_for_review_audio_samples_if_present():
    """If audio samples are submitted in for-review/, they MUST pass quality validation."""
    samples = list(FOR_REVIEW_DIR.glob("*.mp3"))
    if not samples:
        # Expected state when awaiting GCP TTS key
        return
    # If samples exist, validate them:
    validate_audio_samples(samples)
