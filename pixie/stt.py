"""Speech to text with faster-whisper, loaded lazily on first use."""
import logging

from . import config

log = logging.getLogger("pixie.stt")

_model = None


def available() -> bool:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return True


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        log.info("loading whisper model %s (first use)", config.WHISPER_MODEL)
        _model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")
    return _model


def transcribe(wav_path: str) -> str:
    model = _get_model()
    segments, _info = model.transcribe(wav_path)
    return " ".join(s.text.strip() for s in segments).strip()
