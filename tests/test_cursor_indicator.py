from __future__ import annotations

import math
from dataclasses import replace

from PIL import Image, ImageDraw

from cursor_indicator import (
    INDICATOR_IDLE_POLL_FPS,
    INDICATOR_SIZE,
    INDICATOR_SUPERSAMPLE_SCALE,
    INDICATOR_TARGET_FPS,
    CursorIndicatorSnapshot,
    IndicatorAnimator,
    RingPath,
    color_hex,
    indicator_frame,
    muted_color_hex,
    premultiplied_bgra_bytes,
    render_indicator_image,
)

MICROPHONE_COLOR = (220, 53, 69, 255)


def test_traveler_shares_track_centerline_as_radius_and_stroke_change():
    # Check actual Pillow pixels, including displaced centers and the outer lane.
    for radius in (6.5, 25.25, 36, 40.5):
        ring = RingPath(192.75, 191.25, radius, 4)
        for mode in ("raw", "tidy", "fun"):
            for thickness in (1.25, 3.8):
                for processing in (False, True):
                    image = Image.new("RGBA", (384, 384))
                    ring.traveler(
                        ImageDraw.Draw(image),
                        4,
                        38,
                        thickness,
                        MICROPHONE_COLOR,
                        mode,
                        processing=processing,
                        estimated=False,
                    )
                    y = round(ring.cy)
                    xs = [x for x in range(round(ring.cx), 384) if image.getpixel((x, y))[3]]
                    assert xs
                    assert abs((xs[0] + xs[-1]) / 2 - (ring.cx + radius * 4)) <= 1


TRANSCRIBING_COLOR = (255, 166, 0, 255)


def test_bullet_dots_render_without_font_glyphs(monkeypatch):
    def no_font(*args):
        raise AssertionError("Bullet dots must not use a font")

    monkeypatch.setattr("cursor_indicator.indicator_label_font", no_font)
    animator = IndicatorAnimator()
    snapshot = CursorIndicatorSnapshot(True, MICROPHONE_COLOR, bullet_mode=True)
    animator.update(snapshot, 0)
    visual = animator.update(snapshot, 0.3)
    assert visual.bullet_mode
    image = render_indicator_image(visual.frame, visual.color, bullet_mode=True)
    for x in (42, 48, 54):
        assert image.getpixel((x, 89))[3] > 200
    assert image.getpixel((45, 89))[3] < 30
    hidden = render_indicator_image(visual.frame, visual.color, bullet_mode=True, opacity=0)
    assert hidden.getchannel("A").getbbox() is None


def test_bullet_dots_survive_mode_crossfade():
    image = render_indicator_image(
        indicator_frame(0.3),
        MICROPHONE_COLOR,
        bullet_mode=True,
        label="Tidy",
        mode="tidy",
        previous_mode="raw",
        mode_mix=0.5,
    )
    assert image.getpixel((48, 89))[3] > 200


def test_indicator_frame_rotates_and_gently_pulses():
    first = indicator_frame(0.0)
    later = indicator_frame(0.5)

    assert first.arc_start != later.arc_start
    assert 23.5 <= first.radius <= 26.5
    assert 23.5 <= later.radius <= 26.5
    assert 91.0 <= later.arc_extent <= 119.0
    assert math.isfinite(later.arc_width)


def test_indicator_targets_high_refresh_and_faster_processing_motion():
    normal = indicator_frame(0.1)
    processing = indicator_frame(0.1, motion_speed=2.6)

    assert INDICATOR_TARGET_FPS == 120
    assert INDICATOR_IDLE_POLL_FPS == 30
    assert math.isclose(processing.arc_start - normal.arc_start, 30.4)


def test_indicator_colors_preserve_source_identity():
    system_audio = (0, 123, 255, 255)

    assert color_hex(MICROPHONE_COLOR) == "#dc3545"
    assert color_hex(system_audio) == "#007bff"
    assert muted_color_hex(MICROPHONE_COLOR) == "#5c161d"


def test_indicator_animator_expands_from_cursor_on_entry():
    animator = IndicatorAnimator()
    recording = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)

    first = animator.update(recording, 0.0)
    middle = animator.update(recording, 0.04)
    settled = animator.update(recording, 0.28)

    assert first.visible is True
    assert first.opacity == 0.0
    assert first.frame.radius < middle.frame.radius < settled.frame.radius
    assert middle.opacity < settled.opacity == 1.0


def test_indicator_animator_preserves_traveler_phase_across_transcription():
    animator = IndicatorAnimator()
    recording = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    transcribing = CursorIndicatorSnapshot(True, TRANSCRIBING_COLOR, motion_speed=2.6)
    animator.update(recording, 0.0)
    before = animator.update(recording, 0.2)

    crossing = animator.update(transcribing, 0.201)
    phase_delta = (crossing.frame.arc_start - before.frame.arc_start) % 360.0
    settled = animator.update(transcribing, 0.3)

    assert 0.0 < phase_delta < 1.0
    assert crossing.color != MICROPHONE_COLOR
    assert crossing.color != TRANSCRIBING_COLOR
    assert all(
        abs(actual - target) <= 2
        for actual, target in zip(settled.color, TRANSCRIBING_COLOR, strict=True)
    )


def test_indicator_animator_contracts_into_cursor_after_completion():
    animator = IndicatorAnimator()
    recording = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    hidden = CursorIndicatorSnapshot(False, MICROPHONE_COLOR)
    animator.update(recording, 0.0)
    settled = animator.update(recording, 0.16)

    outro_start = animator.update(hidden, 0.17)
    retracting = animator.update(hidden, 0.27)
    finished = animator.update(hidden, 0.38)

    assert outro_start.visible is True
    assert retracting.visible is True
    assert retracting.frame.radius < settled.frame.radius
    assert 0.0 < retracting.opacity < 1.0
    assert finished.visible is False


def test_supersampled_indicator_has_smooth_alpha_edges():
    image = render_indicator_image(indicator_frame(0.25), (220, 53, 69, 255))
    alpha_values = set(image.getchannel("A").getdata())

    assert image.size == (INDICATOR_SIZE, INDICATOR_SIZE)
    assert INDICATOR_SUPERSAMPLE_SCALE == 4
    assert 0 in alpha_values
    assert 255 in alpha_values
    assert any(0 < alpha < 255 for alpha in alpha_values)


def test_premultiplied_bgra_bytes_scale_color_channels_by_alpha():
    image = Image.new("RGBA", (1, 1), (200, 100, 50, 128))

    assert premultiplied_bgra_bytes(image) == bytes((25, 50, 100, 128))


def test_voice_response_is_smoothed_bounded_and_releases():
    animator = IndicatorAnimator()
    quiet = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    animator.update(quiet, 0.0)
    animator.update(quiet, 0.2)
    loud = replace(quiet, audio_level=1.0)
    animator.update(loud, 0.21)
    assert 0 < animator.audio_level < 1
    animator.update(loud, 0.3)
    peak = animator.audio_level
    animator.update(quiet, 0.31)
    assert 0 < animator.audio_level < peak
    visual = animator.update(replace(quiet, audio_level=float("nan")), 0.4)
    assert math.isfinite(visual.frame.radius)
    assert visual.frame.radius < 29


def test_mode_change_crossfades_without_moving_traveler():
    animator = IndicatorAnimator()
    raw = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    animator.update(raw, 0)
    before = animator.update(raw, 0.2)
    tidy = replace(raw, mode="tidy")
    after = animator.update(tidy, 0.2)
    assert after.frame == before.frame
    assert after.previous_mode == "raw"
    assert after.mode_mix == 0
    assert animator.update(tidy, 0.31).mode_mix == 1


def test_all_activity_frames_render_unclipped_including_entry_and_exit():
    for activity in ("recording", "transcribing", "rewriting", "success", "error"):
        animator = IndicatorAnimator()
        snapshot = CursorIndicatorSnapshot(
            True, MICROPHONE_COLOR, activity=activity, audio_level=1.0
        )
        for index in range(50):
            visual = animator.update(snapshot, index / 120)
            image = render_indicator_image(
                visual.frame,
                visual.color,
                opacity=visual.opacity,
                activity=visual.activity,
                mode="fun",
                previous_mode="tidy",
                mode_mix=0.5,
            )
            bounds = image.getbbox()
            if bounds:
                assert all(value > 0 for value in bounds[:2])
                assert all(value < INDICATOR_SIZE for value in bounds[2:])


def test_rewriting_and_error_have_distinct_geometry():
    frame = indicator_frame(0.3)
    ordinary = render_indicator_image(frame, MICROPHONE_COLOR)
    for activity in ("rewriting", "error"):
        special = render_indicator_image(frame, MICROPHONE_COLOR, activity=activity)
        assert ordinary.tobytes() != special.tobytes()


def test_quick_release_retracts_from_current_size_without_flashing_full_ring():
    animator = IndicatorAnimator()
    recording = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    animator.update(recording, 0.0)
    before = animator.update(recording, 0.025)
    released = animator.update(replace(recording, visible=False), 0.025)
    assert released.frame.radius == before.frame.radius
    assert released.opacity == before.opacity


def test_new_activity_reverses_collapse_without_snapping_to_full_size():
    animator = IndicatorAnimator()
    recording = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    hidden = replace(recording, visible=False)
    animator.update(recording, 0.0)
    animator.update(recording, 0.2)
    animator.update(hidden, 0.21)
    before = animator.update(hidden, 0.35)
    resumed = animator.update(recording, 0.35)
    assert resumed.frame.radius == before.frame.radius
    assert resumed.opacity == before.opacity
    assert resumed.frame.arc_start == before.frame.arc_start
    settled = animator.update(recording, 0.52)
    assert settled.opacity == 1.0
    assert settled.frame.radius > resumed.frame.radius


def test_repeated_terminal_activity_gets_a_fresh_flourish_after_hiding():
    animator = IndicatorAnimator()
    success = CursorIndicatorSnapshot(True, MICROPHONE_COLOR, activity="success")
    animator.update(success, 1.0)
    first = animator.update(success, 1.17)
    animator.update(replace(success, visible=False), 1.4)
    assert not animator.update(replace(success, visible=False), 1.7).visible
    animator.update(success, 5.0)
    repeated = animator.update(success, 5.17)
    assert math.isclose(first.frame.radius, repeated.frame.radius)


def test_repeated_interruption_cycles_stay_bounded_and_eventually_hide():
    animator = IndicatorAnimator()
    snapshot = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    for index in range(600):
        visible = index % 19 < 9
        now = index / 120
        visual = animator.update(replace(snapshot, visible=visible), now)
        assert 0.0 <= visual.opacity <= 1.0
        assert 0.0 <= visual.frame.radius < 29.0
        if index % 19 in (8, 18):
            reversed_visual = animator.update(replace(snapshot, visible=not visible), now)
            assert reversed_visual.frame == visual.frame
            assert reversed_visual.opacity == visual.opacity
    hidden = replace(snapshot, visible=False)
    animator.update(hidden, 5.0)
    assert not animator.update(hidden, 5.3).visible


def test_entry_has_bounded_overshoot_then_settles_and_exact_extra_sweep():
    animator = IndicatorAnimator()
    recording = CursorIndicatorSnapshot(True, MICROPHONE_COLOR)
    animator.update(recording, 0)
    for i in range(1, 14):
        animator.update(recording, i / 100)
    assert math.isclose(animator.geometry_scale, 1.05)
    for i in range(14, 29):
        animator.update(recording, i / 100)
    assert math.isclose(animator.geometry_scale, 1.0)
    assert math.isclose(animator.phase, (-90 + 190 * 0.28 + 26.6) % 360)


def test_audio_onset_jostles_once_and_settles_under_sustained_audio():
    animator = IndicatorAnimator()
    loud = CursorIndicatorSnapshot(True, MICROPHONE_COLOR, audio_level=0.5)
    frames = [animator.update(loud, i / 120).frame for i in range(120)]
    assert any(math.hypot(f.center_dx, f.center_dy) > 0.05 for f in frames[:30])
    assert all(math.hypot(f.center_dx, f.center_dy) < 1 for f in frames)
    assert frames[-1].center_dx == frames[-1].center_dy == 0
    assert not animator.jostle_armed
    assert len(animator.impulses) == 0


def test_silent_input_has_no_jostle_and_threshold_value_is_safe():
    for level in (0.0, 0.12, float("nan"), float("inf")):
        animator = IndicatorAnimator()
        snapshot = CursorIndicatorSnapshot(True, MICROPHONE_COLOR, audio_level=level)
        for i in range(700):
            frame = animator.update(snapshot, i / 120).frame
            assert frame.center_dx == frame.center_dy == 0
            assert math.isfinite(frame.radius)


def test_flourish_and_audio_motion_are_consistent_across_refresh_rates():
    results = []
    for fps in (60, 120, 144, 240):
        animator = IndicatorAnimator()
        snapshot = CursorIndicatorSnapshot(True, MICROPHONE_COLOR, audio_level=0.5)
        for i in range(fps // 6 + 1):
            frame = animator.update(snapshot, i / fps).frame
        results.append(frame)
    baseline = results[0]
    for frame in results[1:]:
        assert abs(frame.radius - baseline.radius) < 0.15
        assert (
            abs((frame.arc_start + frame.arc_extent) - (baseline.arc_start + baseline.arc_extent))
            < 0.5
        )
        assert (
            math.hypot(frame.center_dx - baseline.center_dx, frame.center_dy - baseline.center_dy)
            < 0.05
        )


def test_fitted_feedback_font_is_reused():
    from cursor_indicator import indicator_label_font

    label = "Auto: unavailable"
    font = indicator_label_font(4, label, 64)
    assert font.getlength(label) <= (64 - 8) * 4
    assert indicator_label_font(4, label, 64) is font
