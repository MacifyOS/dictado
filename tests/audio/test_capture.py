from dictado.audio.capture import Capture


def test_microphone_command() -> None:
    cmd = Capture("mic", lambda _b, _t: None, target="echo-cancel-source").command()
    assert cmd[0] == "pw-record"
    assert cmd[-3:] == ["--target", "echo-cancel-source", "-"]
    assert "stream.capture.sink=true" not in " ".join(cmd)


def test_system_audio_records_the_speakers() -> None:
    cmd = Capture("system", lambda _b, _t: None).command()
    assert "stream.capture.sink=true" in " ".join(cmd)
    assert "--target" not in cmd
