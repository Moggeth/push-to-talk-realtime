from PIL import ImageChops

from motion_studio import CONCEPTS, LIGHT, MODES, render, scene_at


def test_continuous_release_and_noninterrupting_completion():
    assert scene_at(2, "Sequence")[:2] == (1, 0)
    mic, job, *_ = scene_at(2.07, "Sequence")
    assert 0 < mic < 1 and 0 < job < 1
    assert scene_at(5, "Sequence")[:2] == (1, 1)
    assert scene_at(7.3, "Sequence")[0] == 1
    assert 0 < scene_at(7.3, "Sequence")[2] < 1
    assert scene_at(8, "Sequence")[:3] == (1, 0, -1)


def test_each_study_has_distinct_animated_states_and_modes():
    for i in range(len(CONCEPTS)):
        for scene in ("Listening", "Transcribing", "Overlap"):
            frames = [render(i, mode, 1.2, scene, 52, LIGHT) for mode in MODES]
            assert len({im.tobytes() for im in frames}) == 3
            for mode, frame in zip(MODES, frames, strict=True):
                assert ImageChops.difference(
                    frame, render(i, mode, 1.5, scene, 52, LIGHT)
                ).getbbox()
                assert frame.getpixel((0, 0)) == (242, 243, 245)
        for mode in MODES:
            finish = render(i, mode, 7.15)
            assert ImageChops.difference(finish, render(i, mode, 7.15, "Listening")).getbbox()
