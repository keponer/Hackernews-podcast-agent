"""Unit tests for the Quality Control and Pitch-Gating module."""

from unittest import mock

import numpy as np

from tts_server.quality_control import (
    GatedAudioSynthesizer,
    compare_pitch,
)


def test_compare_pitch() -> None:
    """Verify pitch comparison boundaries and fallback triggers."""
    # Under tolerance
    assert compare_pitch(150.0, 155.0, 10.0) is True
    # Over tolerance
    assert compare_pitch(150.0, 165.0, 10.0) is False
    # Analysis failed triggers
    assert compare_pitch(-1.0, 150.0, 10.0) is True
    assert compare_pitch(150.0, -1.0, 10.0) is True


@mock.patch("tts_server.quality_control.analyze_pitch")
def test_gated_synthesizer_immediate_success(
    mock_analyze_pitch: mock.MagicMock,
) -> None:
    """Verify synthesizer exits immediately if the first attempt meets all gates."""
    mock_engine = mock.MagicMock()
    mock_engine.sample_rate = 16000

    # 26 characters. 2.0 seconds duration = 13.0 chars/s (exactly meets threshold)
    wave = np.zeros(32000, dtype=np.float32)
    mock_engine.generate_segment.return_value = ([wave], 16000)
    mock_analyze_pitch.return_value = (
        155.0  # Gold is 150.0, dev 5.0 is <= 10.0 tolerance
    )

    synth = GatedAudioSynthesizer(engine=mock_engine, gold_f0=150.0)

    with mock.patch("tts_server.quality_control.settings") as mock_settings:
        mock_settings.MAX_RETRIES = 5
        mock_settings.SPEED_THRESHOLD = 13.0
        mock_settings.PITCH_TOLERANCE_HZ = 10.0

        wavs, sr, speed, duration = synth.generate_segment_with_retry(
            segment="abcdefghijklmnopqrstuvwxyz",  # 26 chars
            speaker="ryan",
        )

        assert mock_engine.generate_segment.call_count == 1
        assert speed == 13.0
        assert duration == 2.0
        assert sr == 16000
        assert len(wavs) == 1
        assert np.array_equal(wavs[0], wave)


@mock.patch("tts_server.quality_control.analyze_pitch")
def test_gated_synthesizer_selection_rules_speed_tie(
    mock_analyze_pitch: mock.MagicMock,
) -> None:
    """Verify rule: pick fastest generation if multiple meet pitch tolerance."""
    mock_engine = mock.MagicMock()
    mock_engine.sample_rate = 16000

    # Two attempts, both fail speed (threshold=13.0), but both are pitch ok.
    # Attempt 1: 26 chars, 4.0s = 6.5 chars/s, pitch dev = 5.0
    # Attempt 2: 26 chars, 3.0s = 8.67 chars/s, pitch dev = 8.0
    wave1 = np.zeros(64000, dtype=np.float32)
    wave2 = np.zeros(48000, dtype=np.float32)

    mock_engine.generate_segment.side_effect = [
        ([wave1], 16000),
        ([wave2], 16000),
    ]

    mock_analyze_pitch.side_effect = [
        155.0,  # Attempt 1
        158.0,  # Attempt 2
    ]

    synth = GatedAudioSynthesizer(engine=mock_engine, gold_f0=150.0)

    with mock.patch("tts_server.quality_control.settings") as mock_settings:
        mock_settings.MAX_RETRIES = 2
        mock_settings.SPEED_THRESHOLD = 13.0
        mock_settings.PITCH_TOLERANCE_HZ = 10.0

        wavs, sr, speed, duration = synth.generate_segment_with_retry(
            segment="abcdefghijklmnopqrstuvwxyz",
            speaker="ryan",
        )

        # Runs full 2 attempts because none meets the speed threshold
        assert mock_engine.generate_segment.call_count == 2
        # Should select Attempt 2 as it is faster than Attempt 1 (both being pitch-ok)
        assert speed == 26 / 3.0
        assert duration == 3.0
        assert np.array_equal(wavs[0], wave2)


@mock.patch("tts_server.quality_control.analyze_pitch")
def test_gated_synthesizer_selection_rules_pitch_fallback(
    mock_analyze_pitch: mock.MagicMock,
) -> None:
    """Verify rule: if all fail pitch, pick the one closest to gold reference."""
    mock_engine = mock.MagicMock()
    mock_engine.sample_rate = 16000

    # Two attempts, both pass speed (13.0), but both fail pitch (tolerance=10.0).
    # Attempt 1: 26 chars, 2.0s = 13.0 chars/s, pitch dev = 15.0 (F0=165)
    # Attempt 2: 26 chars, 2.0s = 13.0 chars/s, pitch dev = 12.0 (F0=162)
    wave1 = np.zeros(32000, dtype=np.float32)
    wave2 = np.zeros(32000, dtype=np.float32)

    mock_engine.generate_segment.side_effect = [
        ([wave1], 16000),
        ([wave2], 16000),
    ]

    mock_analyze_pitch.side_effect = [
        165.0,  # Attempt 1 (diff = 15)
        162.0,  # Attempt 2 (diff = 12)
    ]

    synth = GatedAudioSynthesizer(engine=mock_engine, gold_f0=150.0)

    with mock.patch("tts_server.quality_control.settings") as mock_settings:
        mock_settings.MAX_RETRIES = 2
        mock_settings.SPEED_THRESHOLD = 13.0
        mock_settings.PITCH_TOLERANCE_HZ = 10.0

        wavs, sr, speed, duration = synth.generate_segment_with_retry(
            segment="abcdefghijklmnopqrstuvwxyz",
            speaker="ryan",
        )

        assert mock_engine.generate_segment.call_count == 2
        # Should select Attempt 2 because it has lower pitch deviation (12 vs 15)
        assert np.array_equal(wavs[0], wave2)


def test_is_better_attempt() -> None:
    """Verify that _is_better_attempt makes correct gating decisions."""
    synth = GatedAudioSynthesizer(engine=mock.MagicMock(), gold_f0=150.0)

    # 1. No best attempt yet: current is always better
    assert (
        synth._is_better_attempt(
            current_is_correct=False,
            pitch_ok=False,
            speed=10.0,
            pitch_diff=15.0,
            best_wavs_len=0,
            best_pitch_ok=False,
            best_speed=-1.0,
            best_pitch_diff=float("inf"),
        )
        is True
    )

    # 2. Current meets all gates (correct): always better than a suboptimal best
    assert (
        synth._is_better_attempt(
            current_is_correct=True,
            pitch_ok=True,
            speed=13.5,
            pitch_diff=2.0,
            best_wavs_len=1,
            best_pitch_ok=True,
            best_speed=10.0,  # low speed
            best_pitch_diff=2.0,
        )
        is True
    )

    # 3. Current is pitch-ok, best is not: current is better
    assert (
        synth._is_better_attempt(
            current_is_correct=False,  # low speed
            pitch_ok=True,
            speed=10.0,
            pitch_diff=5.0,
            best_wavs_len=1,
            best_pitch_ok=False,  # failed pitch
            best_speed=14.0,  # high speed
            best_pitch_diff=12.0,
        )
        is True
    )

    # 4. Both pitch-ok: select faster speed
    assert (
        synth._is_better_attempt(
            current_is_correct=False,
            pitch_ok=True,
            speed=12.0,  # current is faster
            pitch_diff=5.0,
            best_wavs_len=1,
            best_pitch_ok=True,
            best_speed=10.0,
            best_pitch_diff=5.0,
        )
        is True
    )
    assert (
        synth._is_better_attempt(
            current_is_correct=False,
            pitch_ok=True,
            speed=8.0,  # current is slower
            pitch_diff=5.0,
            best_wavs_len=1,
            best_pitch_ok=True,
            best_speed=10.0,
            best_pitch_diff=5.0,
        )
        is False
    )

    # 5. Both pitch-fail: select closer pitch diff
    assert (
        synth._is_better_attempt(
            current_is_correct=False,
            pitch_ok=False,
            speed=14.0,
            pitch_diff=11.0,  # current is closer
            best_wavs_len=1,
            best_pitch_ok=False,
            best_speed=14.0,
            best_pitch_diff=15.0,
        )
        is True
    )
    assert (
        synth._is_better_attempt(
            current_is_correct=False,
            pitch_ok=False,
            speed=14.0,
            pitch_diff=18.0,  # current is further
            best_wavs_len=1,
            best_pitch_ok=False,
            best_speed=14.0,
            best_pitch_diff=15.0,
        )
        is False
    )

    # 6. Both pitch-fail and same pitch diff: select faster speed
    assert (
        synth._is_better_attempt(
            current_is_correct=False,
            pitch_ok=False,
            speed=15.0,  # current is faster
            pitch_diff=12.0,
            best_wavs_len=1,
            best_pitch_ok=False,
            best_speed=12.0,
            best_pitch_diff=12.0,
        )
        is True
    )


@mock.patch("tts_server.quality_control.analyze_pitch")
def test_evaluate_attempt(mock_analyze_pitch: mock.MagicMock) -> None:
    """Verify metrics calculation for a single attempt."""
    synth = GatedAudioSynthesizer(engine=mock.MagicMock(), gold_f0=150.0)

    # Wave array: 16000 Hz, 32000 samples = 2.0 seconds duration
    # Segment: 26 characters -> speed = 13.0 chars/s
    wave = np.zeros(32000, dtype=np.float32)
    mock_analyze_pitch.return_value = 155.0

    duration, speed, current_f0, pitch_diff, pitch_ok, current_is_correct = (
        synth._evaluate_attempt(
            wavs=[wave],
            sr=16000,
            segment="abcdefghijklmnopqrstuvwxyz",
            speed_threshold=13.0,
            tolerance_hz=10.0,
        )
    )

    assert duration == 2.0
    assert speed == 13.0
    assert current_f0 == 155.0
    assert pitch_diff == 5.0
    assert pitch_ok is True
    assert current_is_correct is True
