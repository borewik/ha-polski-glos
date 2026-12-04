"""Architectural placeholder for future Polish STT (Speech-to-Text) engine."""

import logging
from typing import Protocol

from wyoming.info import AsrProgram

_LOGGER = logging.getLogger(__name__)


class SttEngine(Protocol):
    """Interface for Wyoming ASR/STT engines to be implemented in v0.2."""

    @property
    def is_ready(self) -> bool:
        """Return True when the STT engine is loaded and ready."""
        ...

    async def warmup(self) -> None:
        """Pre-load the STT model."""
        ...

    def get_asr_programs(self) -> list[AsrProgram]:
        """Return Wyoming AsrProgram descriptors for Describe info."""
        ...

    async def transcribe(
        self,
        audio_pcm: bytes,
        sample_rate: int = 16000,
        language: str | None = None,
    ) -> str:
        """Transcribe 16-bit PCM mono audio into text."""
        ...


class SttPlaceholderEngine:
    """Safe placeholder for Polish STT (planned for v0.2, e.g. sherpa-onnx / Parakeet)."""

    def __init__(self, enabled: bool = False) -> None:
        self._enabled = enabled
        self._warned = False

    @property
    def is_ready(self) -> bool:
        return False

    @property
    def status_message(self) -> str:
        return "Rozpoznawanie mowy STT jest w przygotowaniu – planowane w wersji 0.2.0."

    async def warmup(self) -> None:
        """Log clear status warning if enable_stt is turned on in configuration."""
        if self._enabled and not self._warned:
            _LOGGER.warning(
                "Opcja enable_stt=true została włączona, ale moduł STT jest w przygotowaniu "
                "(planowany w wersji 0.2.0, np. sherpa-onnx / Parakeet). "
                "Serwer uruchamia się bezpiecznie bez usług ASR (asr=[])."
            )
            self._warned = True

    def get_asr_programs(self) -> list[AsrProgram]:
        """Return an empty ASR program list until STT is implemented in v0.2."""
        if self._enabled and not self._warned:
            _LOGGER.warning(
                "Żądanie Describe przy enable_stt=true: moduł STT jest w przygotowaniu "
                "(v0.2.0); zwrócono asr=[]."
            )
            self._warned = True
        return []

    async def transcribe(
        self,
        audio_pcm: bytes,
        sample_rate: int = 16000,
        language: str | None = None,
    ) -> str:
        """Raise NotImplementedError with clear status message."""
        raise NotImplementedError(self.status_message)
