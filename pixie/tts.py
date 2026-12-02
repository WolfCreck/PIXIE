"""Text to speech with Piper (CPU-only)."""
import logging
import os
import subprocess
import uuid

from . import config, persona

log = logging.getLogger("pixie.tts")


def available() -> bool:
    voice = _voice_path()
    if voice is None:
        return False
    try:
        subprocess.run(
            [config.PIPER_BIN, "--help"],
            capture_output=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return True


def _voice_path() -> str | None:
    name = persona.load()["speech"].get("voice", "")
    onnx = os.path.join(config.PIPER_VOICE_DIR, f"{name}.onnx")
    return onnx if os.path.exists(onnx) else None


def synthesize(text: str) -> str | None:
    """Synthesize text to a wav file, return the path or None if unavailable."""
    voice = _voice_path()
    if voice is None or not text.strip():
        return None
    rate = float(persona.load()["speech"].get("rate", 1.0)) or 1.0
    length_scale = max(0.1, min(4.0, 1.0 / rate))
    out_path = os.path.join(config.AUDIO_DIR, f"{uuid.uuid4().hex}.wav")
    try:
        proc = subprocess.run(
            [
                config.PIPER_BIN,
                "--model", voice,
                "--length-scale", str(length_scale),
                "--output_file", out_path,
            ],
            input=text,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0:
            log.warning("piper failed: %s", proc.stderr[-300:])
            return None
    except (OSError, subprocess.TimeoutExpired) as exc:
        log.warning("piper unavailable: %s", exc)
        return None
    return out_path
