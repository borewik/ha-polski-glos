"""Wilga ONNX Text-to-Speech engine wrapper."""

import asyncio
import logging
import os
from pathlib import Path
import time
from typing import TYPE_CHECKING

import numpy as np
from wyoming.info import Attribution, TtsProgram, TtsVoice

from app.config import AddonConfig

if TYPE_CHECKING:
    from wilga import Wilga

_LOGGER = logging.getLogger(__name__)

WILGA_ATTRIBUTION = Attribution(
    name="thelion.ai (CC BY-NC 4.0)",
    url="https://huggingface.co/lion-ai/wilga",
)

VOICE_DESCRIPTIONS: dict[str, str] = {
    "dorota": "Dorota (PL, żeński)",
    "marta": "Marta (PL, żeński)",
    "zosia": "Zosia (PL, żeński)",
    "nela": "Nela (PL, żeński)",
    "tomasz": "Tomasz (PL, męski)",
    "kuba": "Kuba (PL, męski)",
    "jerzy": "Jerzy (PL, męski)",
    "emma": "Emma (EN, żeński)",
    "james": "James (EN, męski)",
    "henry": "Henry (EN, męski)",
}

LANGUAGE_TAGS: dict[str, list[str]] = {
    "pl": ["pl", "pl-PL"],
    "en": ["en", "en-US"],
}


def configure_cache_environment(cache_dir: Path) -> Path:
    """Configure Hugging Face and XDG cache directories before importing wilga."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    hf_home = cache_dir / "huggingface"
    hf_hub_cache = hf_home / "hub"
    hf_hub_cache.mkdir(parents=True, exist_ok=True)

    os.environ["XDG_CACHE_HOME"] = str(cache_dir)
    os.environ["HF_HOME"] = str(hf_home)
    os.environ["HF_HUB_CACHE"] = str(hf_hub_cache)
    return hf_home


class WilgaTtsEngine:
    """Async-safe wrapper around the Wilga ONNX TTS model."""

    def __init__(self, config: AddonConfig) -> None:
        self._config = config
        self._language = config.tts_language
        self._lock = asyncio.Lock()
        self._model: Wilga | None = None
        self._version: str = "0.3.0"
        self._sample_rate: int = 24000
        self._voices: tuple[str, ...] = ()
        self._default_voice: str = config.tts_voice
        self._nothing_to_pronounce_exc: type[Exception] = Exception

    @property
    def sample_rate(self) -> int:
        return self._sample_rate

    @property
    def voices(self) -> tuple[str, ...]:
        return self._voices

    @property
    def default_voice(self) -> str:
        return self._default_voice

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    def _load_sync(self) -> None:
        """Configure cache env vars, import wilga, and load the ONNX model."""
        hf_home = configure_cache_environment(self._config.cache_dir)
        _LOGGER.info(
            "Inicjalizacja silnika Wilga TTS (język=%s, cache=%s)...",
            self._language,
            hf_home,
        )
        start = time.perf_counter()

        import wilga

        model = wilga.load(self._language)
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        self._model = model
        self._version = getattr(wilga, "__version__", "0.3.0")
        self._sample_rate = int(model.sample_rate)
        self._voices = tuple(model.voices)
        self._nothing_to_pronounce_exc = wilga.NothingToPronounce

        if self._config.tts_voice in self._voices:
            self._default_voice = self._config.tts_voice
        else:
            fallback_voice = model.default_voice
            _LOGGER.warning(
                "Wybrany głos %r nie należy do modelu %r (dostępne: %s); użyto domyślnego %r",
                self._config.tts_voice,
                self._language,
                ", ".join(self._voices),
                fallback_voice,
            )
            self._default_voice = fallback_voice

        _LOGGER.info(
            "Wilga TTS gotowy w %.1f ms (sample_rate=%d Hz, domyślny_głos=%s, głosy=%s)",
            elapsed_ms,
            self._sample_rate,
            self._default_voice,
            ", ".join(self._voices),
        )

    async def warmup(self) -> None:
        """Download (if needed) and pre-load the Wilga model into memory."""
        async with self._lock:
            if self._model is None:
                await asyncio.to_thread(self._load_sync)

    def resolve_voice(self, requested_voice: str | None) -> str:
        """Resolve requested voice name with fallback to configured default."""
        if not requested_voice:
            return self._default_voice
        normalized = requested_voice.strip().lower()
        if normalized in self._voices:
            return normalized
        _LOGGER.warning(
            "Nieznany głos %r dla języka %r; użycie domyślnego %r",
            requested_voice,
            self._language,
            self._default_voice,
        )
        return self._default_voice

    def _synthesize_sync(self, text: str, voice: str) -> bytes:
        if self._model is None:
            self._load_sync()
        assert self._model is not None

        start = time.perf_counter()
        try:
            audio = self._model.speak(
                text,
                voice=voice,
                speed=self._config.tts_speed,
                pitch_shift=self._config.tts_pitch_shift,
                pitch_range=self._config.tts_pitch_range,
                sentence_gap=self._config.tts_sentence_gap,
            )
        except self._nothing_to_pronounce_exc:
            _LOGGER.debug("Tekst nie zawiera treści do wymówienia: %r", text)
            return b""

        pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).round().astype("<i2")
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        duration_s = len(pcm) / float(self._sample_rate)
        _LOGGER.info(
            "Synteza Wilga TTS: głos=%s, czas=%.1f ms, długość_audio=%.2f s, znaki=%d",
            voice,
            elapsed_ms,
            duration_s,
            len(text),
        )
        return pcm.tobytes()

    async def synthesize_pcm(self, text: str, voice: str | None = None) -> bytes:
        """Synthesize text into 16-bit PCM mono audio bytes without blocking asyncio."""
        if not text or not text.strip():
            return b""
        if self._model is None:
            await self.warmup()
        target_voice = self.resolve_voice(voice)
        async with self._lock:
            return await asyncio.to_thread(self._synthesize_sync, text, target_voice)

    def get_tts_program(self) -> TtsProgram:
        """Build Wyoming TtsProgram metadata for Describe responses."""
        languages = LANGUAGE_TAGS.get(self._language, [self._language])
        voices = [
            TtsVoice(
                name=voice_name,
                description=VOICE_DESCRIPTIONS.get(voice_name, voice_name),
                attribution=WILGA_ATTRIBUTION,
                installed=True,
                version=self._version,
                languages=languages,
            )
            for voice_name in self._voices
        ]
        return TtsProgram(
            name="wilga",
            description="Polski Głos – Wilga TTS (ONNX, CC BY-NC 4.0)",
            attribution=WILGA_ATTRIBUTION,
            installed=True,
            version=self._version,
            voices=voices,
            supports_synthesize_streaming=True,
        )
