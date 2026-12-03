"""Speech recognition with faster-whisper (CTranslate2, int8 on the CPU)."""

from dictado.engine.whisper import Engine, speech_stamps

__all__ = ["Engine", "speech_stamps"]
