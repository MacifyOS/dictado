from dictado.core.shortcut import Action, PushToTalk


def test_hold_to_talk_stops_on_release() -> None:
    ptt = PushToTalk()
    assert ptt.press(10.0) is Action.START
    assert ptt.release(12.0) is Action.STOP
    assert not ptt.recording


def test_quick_tap_keeps_recording_until_the_next_press() -> None:
    ptt = PushToTalk()
    assert ptt.press(10.0) is Action.START
    assert ptt.release(10.1) is Action.NONE
    assert ptt.recording
    assert ptt.press(20.0) is Action.STOP
    assert ptt.release(20.1) is Action.NONE  # the release of the stopping tap does nothing


def test_threshold_is_inclusive() -> None:
    ptt = PushToTalk(hold_threshold=0.35)
    ptt.press(1.0)
    assert ptt.release(1.35) is Action.STOP


def test_stray_release_does_nothing() -> None:
    ptt = PushToTalk()
    assert ptt.release(5.0) is Action.NONE
    ptt.press(1.0)
    ptt.cancel()
    assert ptt.release(9.0) is Action.NONE
