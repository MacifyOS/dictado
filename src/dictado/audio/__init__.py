"""Audio input: live capture from PipeWire and decoding files with ffmpeg."""

from dictado.audio.capture import Capture, CaptureKind
from dictado.audio.decode import decode_file

__all__ = ["Capture", "CaptureKind", "decode_file"]
