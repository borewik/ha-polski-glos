"""Configuration loader for Polski Głos add-on."""

from dataclasses import dataclass
import json
import logging
import os
from pathlib import Path
from typing import Any

_LOGGER = logging.getLogger(__name__)

DEFAULT_OPTIONS_PATH = Path("/data/options.json")
DEFAULT_DATA_DIR = Path("/data")
SUPPORTED_LANGUAGES = ("pl", "en")


def _parse_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
    return default


def _parse_float(
    value: Any,
    default: float,
    minimum: float,
    maximum: float,
    name: str,
) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        _LOGGER.warning("Nieprawidłowa wartość %s=%r, użyto domyślnej %.2f", name, value, default)
        return default
    if parsed < minimum or parsed > maximum:
        clamped = max(minimum, min(maximum, parsed))
        _LOGGER.warning(
            "Wartość %s=%.3f poza zakresem [%.2f, %.2f], przycięto do %.3f",
            name,
            parsed,
            minimum,
            maximum,
            clamped,
        )
        return clamped
    return parsed


def _parse_int(value: Any, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def _resolve_cache_dir() -> Path:
    env_cache = os.environ.get("POLSKI_GLOS_CACHE_DIR")
    if env_cache:
        return Path(env_cache)
    if DEFAULT_DATA_DIR.is_dir() and os.access(DEFAULT_DATA_DIR, os.W_OK):
        return DEFAULT_DATA_DIR / "cache"
    return Path.cwd() / "cache"


@dataclass(frozen=True, slots=True)
class AddonConfig:
    """Runtime configuration for Polski Głos Wyoming server."""

    enable_tts: bool = True
    tts_voice: str = "dorota"
    tts_language: str = "pl"
    tts_speed: float = 1.0
    tts_pitch_shift: float = 0.0
    tts_pitch_range: float = 1.0
    tts_sentence_gap: float = 0.0
    enable_stt: bool = False
    debug_logging: bool = False
    host: str = "0.0.0.0"
    port: int = 10200
    cache_dir: Path = Path("./cache")


def load_config(options_path: Path | None = None) -> AddonConfig:
    """Load configuration from /data/options.json with environment variable fallback."""
    resolved_options_path = options_path or Path(
        os.environ.get("POLSKI_GLOS_OPTIONS_PATH", str(DEFAULT_OPTIONS_PATH))
    )

    raw_options: dict[str, Any] = {}
    if resolved_options_path.is_file():
        try:
            with resolved_options_path.open("r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            if isinstance(loaded, dict):
                raw_options = loaded
            else:
                _LOGGER.warning(
                    "Plik %s nie zawiera obiektu JSON; użyto wartości domyślnych",
                    resolved_options_path,
                )
        except (OSError, json.JSONDecodeError) as err:
            _LOGGER.warning(
                "Nie udało się odczytać %s (%s); użyto fallbacku zmiennych środowiskowych",
                resolved_options_path,
                err,
            )

    def _get(option_key: str, env_key: str, default: Any) -> Any:
        if option_key in raw_options:
            return raw_options[option_key]
        if env_key in os.environ:
            return os.environ[env_key]
        return default

    language = str(_get("tts_language", "POLSKI_GLOS_TTS_LANGUAGE", "pl")).strip().lower()
    if language not in SUPPORTED_LANGUAGES:
        _LOGGER.warning(
            "Nieobsługiwany język tts_language=%r, użyto domyślnego 'pl'",
            language,
        )
        language = "pl"

    default_voice = "dorota" if language == "pl" else "emma"
    voice = str(_get("tts_voice", "POLSKI_GLOS_TTS_VOICE", default_voice)).strip().lower()
    if not voice:
        voice = default_voice

    return AddonConfig(
        enable_tts=_parse_bool(_get("enable_tts", "POLSKI_GLOS_ENABLE_TTS", True), True),
        tts_voice=voice,
        tts_language=language,
        tts_speed=_parse_float(
            _get("tts_speed", "POLSKI_GLOS_TTS_SPEED", 1.0), 1.0, 0.5, 2.0, "tts_speed"
        ),
        tts_pitch_shift=_parse_float(
            _get("tts_pitch_shift", "POLSKI_GLOS_TTS_PITCH_SHIFT", 0.0),
            0.0,
            -1.0,
            1.0,
            "tts_pitch_shift",
        ),
        tts_pitch_range=_parse_float(
            _get("tts_pitch_range", "POLSKI_GLOS_TTS_PITCH_RANGE", 1.0),
            1.0,
            0.2,
            2.0,
            "tts_pitch_range",
        ),
        tts_sentence_gap=_parse_float(
            _get("tts_sentence_gap", "POLSKI_GLOS_TTS_SENTENCE_GAP", 0.0),
            0.0,
            0.0,
            2.0,
            "tts_sentence_gap",
        ),
        enable_stt=_parse_bool(_get("enable_stt", "POLSKI_GLOS_ENABLE_STT", False), False),
        debug_logging=_parse_bool(
            _get("debug_logging", "POLSKI_GLOS_DEBUG_LOGGING", False), False
        ),
        host=os.environ.get("POLSKI_GLOS_HOST", "0.0.0.0"),
        port=_parse_int(os.environ.get("POLSKI_GLOS_PORT", 10200), 10200, 1, 65535),
        cache_dir=_resolve_cache_dir(),
    )
