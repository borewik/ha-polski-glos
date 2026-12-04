"""Wyoming protocol event handler routing TTS and (future) STT."""

import asyncio
import logging
import re

from wyoming.asr import Transcribe
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Describe, Info, SelectProgram
from wyoming.server import AsyncEventHandler
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
)

from app.config import AddonConfig
from app.engines.stt_placeholder import SttPlaceholderEngine
from app.engines.tts_wilga import WilgaTtsEngine

_LOGGER = logging.getLogger(__name__)

PCM_WIDTH_BYTES = 2
PCM_CHANNELS = 1
AUDIO_CHUNK_BYTES = 4096

# Split streaming text on sentence boundaries without breaking common abbreviations.
_STREAM_SENTENCE_SPLIT = re.compile(
    r"(?<=[.!?…])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9„\"'(])"
)
_ABBREV_END = re.compile(
    r"(?:\b(?:np|itd|itp|tzn|tj|dr|prof|mgr|inż|ul|al|św|ks|gen|płk|nr|godz|tel|"
    r"ok|wg|zob|por|jw|ww|pt|tys|mln|mld|zł|gr|mr|mrs|ms|st)|\b[A-ZĄĆĘŁŃÓŚŹŻ])\.$",
    re.IGNORECASE,
)


def _pop_complete_sentences(buffer: str) -> tuple[list[str], str]:
    """Extract complete sentences from a streaming buffer, keeping any trailing fragment."""
    parts = _STREAM_SENTENCE_SPLIT.split(buffer)
    if len(parts) <= 1:
        return [], buffer

    complete: list[str] = []
    acc = ""
    for piece in parts[:-1]:
        acc = f"{acc} {piece}" if acc else piece
        if not _ABBREV_END.search(acc):
            complete.append(acc)
            acc = ""

    remainder = f"{acc} {parts[-1]}" if acc else parts[-1]
    return complete, remainder


class PolskiGlosEventHandler(AsyncEventHandler):
    """Wyoming AsyncEventHandler for Polski Głos (TTS Wilga + STT placeholder)."""

    def __init__(
        self,
        config: AddonConfig,
        tts_engine: WilgaTtsEngine | None,
        stt_engine: SttPlaceholderEngine,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        super().__init__(reader, writer)
        self._config = config
        self._tts_engine = tts_engine
        self._stt_engine = stt_engine

        self._streaming_active = False
        self._streaming_voice: str | None = None
        self._streaming_buffer = ""
        self._audio_started = False

    async def handle_event(self, event: Event) -> bool:
        """Route incoming Wyoming events."""
        if Describe.is_type(event.type):
            await self._handle_describe()
            return True

        if SelectProgram.is_type(event.type):
            selected = SelectProgram.from_event(event)
            _LOGGER.debug("Wybrano program Wyoming: %s", selected.name)
            return True

        if SynthesizeStart.is_type(event.type):
            await self._handle_synthesize_start(SynthesizeStart.from_event(event))
            return True

        if SynthesizeChunk.is_type(event.type):
            await self._handle_synthesize_chunk(SynthesizeChunk.from_event(event))
            return True

        if SynthesizeStop.is_type(event.type):
            await self._handle_synthesize_stop()
            return True

        if Synthesize.is_type(event.type):
            await self._handle_synthesize(Synthesize.from_event(event))
            return True

        if Transcribe.is_type(event.type):
            _LOGGER.warning(
                "Odebrano żądanie Transcribe, ale moduł STT jest w przygotowaniu (v0.2.0)"
            )
            await self.write_event(
                Error(
                    text=self._stt_engine.status_message,
                    code="stt_not_implemented",
                ).event()
            )
            return True

        _LOGGER.debug("Zignorowano nieobsługiwane zdarzenie Wyoming: %s", event.type)
        return True

    async def _handle_describe(self) -> None:
        tts_programs = (
            [self._tts_engine.get_tts_program()]
            if self._config.enable_tts and self._tts_engine is not None
            else []
        )
        asr_programs = self._stt_engine.get_asr_programs()
        info = Info(tts=tts_programs, asr=asr_programs)
        await self.write_event(info.event())

    async def _emit_audio_start(self, rate: int) -> None:
        if not self._audio_started:
            await self.write_event(
                AudioStart(
                    rate=rate,
                    width=PCM_WIDTH_BYTES,
                    channels=PCM_CHANNELS,
                ).event()
            )
            self._audio_started = True

    async def _emit_pcm_chunks(self, pcm_bytes: bytes, rate: int) -> None:
        if not pcm_bytes:
            return
        await self._emit_audio_start(rate)
        for offset in range(0, len(pcm_bytes), AUDIO_CHUNK_BYTES):
            chunk = pcm_bytes[offset : offset + AUDIO_CHUNK_BYTES]
            await self.write_event(
                AudioChunk(
                    audio=chunk,
                    rate=rate,
                    width=PCM_WIDTH_BYTES,
                    channels=PCM_CHANNELS,
                ).event()
            )

    async def _handle_synthesize(self, synthesize: Synthesize) -> None:
        if self._streaming_active:
            # Home Assistant sends a trailing Synthesize event before SynthesizeStop
            # for backwards compatibility after streaming SynthesizeChunk events.
            _LOGGER.debug(
                "Pominięto zdarzenie Synthesize – tekst został obsłużony strumieniowo"
            )
            return

        if not self._config.enable_tts or self._tts_engine is None:
            await self.write_event(
                Error(
                    text="Silnik TTS jest wyłączony w konfiguracji dodatku.",
                    code="tts_disabled",
                ).event()
            )
            return

        requested_voice = synthesize.voice.name if synthesize.voice else None
        try:
            pcm_bytes = await self._tts_engine.synthesize_pcm(
                synthesize.text,
                voice=requested_voice,
            )
        except Exception as err:
            _LOGGER.exception("Błąd podczas syntezy TTS: %s", err)
            await self.write_event(
                Error(text=f"Błąd syntezy TTS: {err}", code="tts_error").event()
            )
            return

        rate = self._tts_engine.sample_rate
        self._audio_started = False
        await self._emit_audio_start(rate)
        await self._emit_pcm_chunks(pcm_bytes, rate)
        await self.write_event(AudioStop().event())
        self._audio_started = False

    async def _handle_synthesize_start(self, synth_start: SynthesizeStart) -> None:
        if not self._config.enable_tts or self._tts_engine is None:
            await self.write_event(
                Error(
                    text="Silnik TTS jest wyłączony w konfiguracji dodatku.",
                    code="tts_disabled",
                ).event()
            )
            return

        self._streaming_active = True
        self._streaming_voice = synth_start.voice.name if synth_start.voice else None
        self._streaming_buffer = ""
        self._audio_started = False

    async def _handle_synthesize_chunk(self, synth_chunk: SynthesizeChunk) -> None:
        if not self._config.enable_tts or self._tts_engine is None:
            return
        if not self._streaming_active:
            self._streaming_active = True
            self._streaming_voice = None
            self._streaming_buffer = ""
            self._audio_started = False

        self._streaming_buffer += synth_chunk.text
        sentences, remainder = _pop_complete_sentences(self._streaming_buffer)
        self._streaming_buffer = remainder

        for sentence in sentences:
            try:
                pcm_bytes = await self._tts_engine.synthesize_pcm(
                    sentence,
                    voice=self._streaming_voice,
                )
            except Exception as err:
                _LOGGER.exception("Błąd strumieniowej syntezy TTS: %s", err)
                await self.write_event(
                    Error(text=f"Błąd syntezy TTS: {err}", code="tts_error").event()
                )
                return
            await self._emit_pcm_chunks(pcm_bytes, self._tts_engine.sample_rate)

    async def _handle_synthesize_stop(self) -> None:
        if not self._config.enable_tts or self._tts_engine is None:
            self._streaming_active = False
            self._streaming_buffer = ""
            self._audio_started = False
            self._streaming_voice = None
            return

        try:
            trailing = self._streaming_buffer.strip()
            if trailing:
                pcm_bytes = await self._tts_engine.synthesize_pcm(
                    trailing,
                    voice=self._streaming_voice,
                )
                await self._emit_pcm_chunks(pcm_bytes, self._tts_engine.sample_rate)

            await self._emit_audio_start(self._tts_engine.sample_rate)
            await self.write_event(AudioStop().event())
            await self.write_event(SynthesizeStopped().event())
        except Exception as err:
            _LOGGER.exception("Błąd kończenia strumieniowej syntezy TTS: %s", err)
            await self.write_event(
                Error(text=f"Błąd syntezy TTS: {err}", code="tts_error").event()
            )
        finally:
            self._streaming_active = False
            self._streaming_buffer = ""
            self._audio_started = False
            self._streaming_voice = None
