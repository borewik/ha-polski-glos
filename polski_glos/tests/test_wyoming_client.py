"""Integration test client for Polski Głos Wyoming server."""

import argparse
import asyncio
from contextlib import asynccontextmanager, suppress
from functools import partial
import os
from pathlib import Path
import sys
import tempfile
import time
import wave

from wyoming.asr import Transcribe
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient
from wyoming.error import Error
from wyoming.info import Describe, Info
from wyoming.server import AsyncTcpServer
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
    SynthesizeVoice,
)

# Ensure polski_glos/ is on sys.path when invoked directly as a script.
ADDON_ROOT = Path(__file__).resolve().parents[1]
if str(ADDON_ROOT) not in sys.path:
    sys.path.insert(0, str(ADDON_ROOT))

from app.config import AddonConfig, load_config  # noqa: E402
from app.engines.stt_placeholder import SttPlaceholderEngine  # noqa: E402
from app.engines.tts_wilga import WilgaTtsEngine  # noqa: E402
from app.wyoming_server import PolskiGlosEventHandler  # noqa: E402

SAMPLE_POLISH_TEXT = (
    "Cześć! W altanie jest dzisiaj 6,5 stopnia Celsjusza, "
    "a wilgotność wynosi 62 procent."
)
EXPECTED_POLISH_VOICES = {
    "dorota",
    "marta",
    "zosia",
    "nela",
    "tomasz",
    "kuba",
    "jerzy",
}


@asynccontextmanager
async def running_local_server(
    port: int,
    *,
    enable_stt: bool = False,
    cache_dir: Path | None = None,
):
    """Start Polski Głos Wyoming server in the current event loop for testing."""
    resolved_cache = cache_dir or (ADDON_ROOT / "cache")
    config = AddonConfig(
        enable_tts=True,
        tts_voice="dorota",
        tts_language="pl",
        tts_speed=1.0,
        tts_pitch_shift=0.0,
        tts_pitch_range=1.0,
        tts_sentence_gap=0.0,
        enable_stt=enable_stt,
        debug_logging=True,
        host="127.0.0.1",
        port=port,
        cache_dir=resolved_cache,
    )
    tts_engine = WilgaTtsEngine(config)
    await tts_engine.warmup()
    stt_engine = SttPlaceholderEngine(enabled=config.enable_stt)
    await stt_engine.warmup()

    server = AsyncTcpServer("127.0.0.1", port)
    handler_factory = partial(PolskiGlosEventHandler, config, tts_engine, stt_engine)
    task = asyncio.create_task(server.run(handler_factory))
    await asyncio.sleep(0.1)
    try:
        yield config
    finally:
        await server.stop()
        with suppress(asyncio.CancelledError):
            await task


async def check_describe(host: str, port: int) -> Info:
    """Send Describe and assert Wilga TTS metadata and voices."""
    async with AsyncTcpClient(host, port) as client:
        await client.write_event(Describe().event())
        event = await asyncio.wait_for(client.read_event(), timeout=10.0)
        assert event is not None, "Brak odpowiedzi na Describe"
        assert Info.is_type(event.type), f"Oczekiwano Info, otrzymano {event.type}"
        info = Info.from_event(event)

    assert len(info.tts) == 1, f"Oczekiwano 1 programu TTS, jest: {len(info.tts)}"
    tts_prog = info.tts[0]
    assert tts_prog.name == "wilga", f"Nieoczekiwana nazwa TTS: {tts_prog.name}"
    assert tts_prog.installed is True
    assert tts_prog.supports_synthesize_streaming is True
    assert "thelion.ai" in tts_prog.attribution.name
    assert tts_prog.attribution.url == "https://huggingface.co/lion-ai/wilga"
    assert info.asr == [], f"Oczekiwano asr=[], otrzymano: {info.asr}"

    voice_names = {voice.name for voice in tts_prog.voices}
    missing = EXPECTED_POLISH_VOICES - voice_names
    assert not missing, f"Brak polskich głosów w Describe: {missing}"
    return info


async def check_synthesize(
    host: str,
    port: int,
    text: str,
    voice_name: str | None,
    output_wav: Path | None = None,
) -> tuple[float, float, int]:
    """Send Synthesize, validate AudioStart/AudioChunk/AudioStop, optionally write WAV."""
    start = time.perf_counter()
    audio_start: AudioStart | None = None
    pcm_chunks: list[bytes] = []
    got_stop = False

    async with AsyncTcpClient(host, port) as client:
        voice = SynthesizeVoice(name=voice_name) if voice_name else None
        await client.write_event(Synthesize(text=text, voice=voice).event())

        while True:
            event = await asyncio.wait_for(client.read_event(), timeout=30.0)
            assert event is not None, "Połączenie przerwane przed AudioStop"
            assert not Error.is_type(event.type), f"Otrzymano Error: {event.data}"
            if AudioStart.is_type(event.type):
                audio_start = AudioStart.from_event(event)
            elif AudioChunk.is_type(event.type):
                chunk = AudioChunk.from_event(event)
                assert chunk.audio, "Odebrano pusty AudioChunk"
                pcm_chunks.append(chunk.audio)
            elif AudioStop.is_type(event.type):
                got_stop = True
                break

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert audio_start is not None, "Nie otrzymano AudioStart"
    assert got_stop, "Nie otrzymano AudioStop"
    assert audio_start.rate == 24000, f"Nieoczekiwany sample_rate: {audio_start.rate}"
    assert audio_start.width == 2
    assert audio_start.channels == 1

    pcm_data = b"".join(pcm_chunks)
    if text.strip() and any(ch.isalnum() for ch in text):
        assert len(pcm_data) > 0, "Oczekiwano niepustych danych audio dla tekstu"
    duration_s = len(pcm_data) / (audio_start.rate * audio_start.width * audio_start.channels)

    if output_wav is not None:
        with wave.open(str(output_wav), "wb") as wav_file:
            wav_file.setnchannels(audio_start.channels)
            wav_file.setsampwidth(audio_start.width)
            wav_file.setframerate(audio_start.rate)
            wav_file.writeframes(pcm_data)

        with wave.open(str(output_wav), "rb") as wav_check:
            assert wav_check.getframerate() == 24000
            assert wav_check.getnchannels() == 1
            assert wav_check.getsampwidth() == 2
            assert wav_check.getnframes() == len(pcm_data) // 2

    return elapsed_ms, duration_s, len(pcm_data)


async def check_streaming_synthesize(host: str, port: int) -> tuple[float, float]:
    """Verify SynthesizeStart/Chunk/Stop (+ backwards-compat Synthesize) flow."""
    start = time.perf_counter()
    chunks_in = ["Cześć! ", "W altanie jest dzisiaj 6,5 stopnia Celsjusza. ", "Miłego dnia!"]
    full_text = "".join(chunks_in)

    audio_start: AudioStart | None = None
    pcm_chunks: list[bytes] = []
    got_audio_stop = False
    got_synth_stopped = False

    async with AsyncTcpClient(host, port) as client:
        voice = SynthesizeVoice(name="dorota")
        await client.write_event(SynthesizeStart(voice=voice).event())
        for piece in chunks_in:
            await client.write_event(SynthesizeChunk(text=piece).event())
        # Simulate Home Assistant's backwards-compatibility trailing Synthesize event
        await client.write_event(Synthesize(text=full_text, voice=voice).event())
        await client.write_event(SynthesizeStop().event())

        while True:
            event = await asyncio.wait_for(client.read_event(), timeout=30.0)
            assert event is not None, "Połączenie przerwane przed SynthesizeStopped"
            assert not Error.is_type(event.type), f"Otrzymano Error: {event.data}"
            if AudioStart.is_type(event.type):
                audio_start = AudioStart.from_event(event)
            elif AudioChunk.is_type(event.type):
                pcm_chunks.append(AudioChunk.from_event(event).audio)
            elif AudioStop.is_type(event.type):
                got_audio_stop = True
            elif SynthesizeStopped.is_type(event.type):
                got_synth_stopped = True
                break

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert audio_start is not None
    assert got_audio_stop
    assert got_synth_stopped
    pcm_data = b"".join(pcm_chunks)
    assert len(pcm_data) > 0
    duration_s = len(pcm_data) / (audio_start.rate * audio_start.width * audio_start.channels)
    return elapsed_ms, duration_s


async def check_stt_placeholder_error(host: str, port: int) -> None:
    """Verify Transcribe returns a safe Error instead of crashing the server."""
    async with AsyncTcpClient(host, port) as client:
        await client.write_event(Transcribe(language="pl").event())
        event = await asyncio.wait_for(client.read_event(), timeout=10.0)
        assert event is not None
        assert Error.is_type(event.type), f"Oczekiwano Error dla STT, otrzymano {event.type}"
        err = Error.from_event(event)
        assert err.code == "stt_not_implemented"


async def run_suite(host: str, port: int, output_dir: Path, include_local_stt_test: bool) -> None:
    """Run the full verification suite against a Wyoming server."""
    info = await check_describe(host, port)
    print(f"[PASS] Describe: program={info.tts[0].name}, głosy={len(info.tts[0].voices)}")

    wav_dorota = output_dir / "test_output.wav"
    ms_dorota, dur_dorota, bytes_dorota = await check_synthesize(
        host, port, SAMPLE_POLISH_TEXT, "dorota", wav_dorota
    )
    print(
        f"[PASS] Synthesize (dorota): czas={ms_dorota:.1f} ms, "
        f"audio={dur_dorota:.2f} s ({bytes_dorota} B), plik={wav_dorota}"
    )

    ms_tomasz, dur_tomasz, bytes_tomasz = await check_synthesize(
        host, port, SAMPLE_POLISH_TEXT, "tomasz"
    )
    print(
        f"[PASS] Synthesize (tomasz): czas={ms_tomasz:.1f} ms, "
        f"audio={dur_tomasz:.2f} s ({bytes_tomasz} B)"
    )

    ms_stream, dur_stream = await check_streaming_synthesize(host, port)
    print(
        f"[PASS] Synthesize streaming: czas={ms_stream:.1f} ms, audio={dur_stream:.2f} s"
    )

    _, dur_empty, bytes_empty = await check_synthesize(host, port, "", "dorota")
    assert bytes_empty == 0 and dur_empty == 0.0
    print("[PASS] Edge case (pusty tekst ''): AudioStart + AudioStop bez błędu")

    _, dur_punct, bytes_punct = await check_synthesize(host, port, "...", "dorota")
    assert bytes_punct == 0 and dur_punct == 0.0
    print("[PASS] Edge case (tylko znaki '...'): AudioStart + AudioStop bez błędu")

    _, dur_unknown, bytes_unknown = await check_synthesize(
        host, port, "Test fallbacku głosu.", "nieznany_glos"
    )
    assert bytes_unknown > 0 and dur_unknown > 0.0
    print("[PASS] Edge case (nieznany głos -> fallback na domyślny)")

    await check_stt_placeholder_error(host, port)
    print("[PASS] Edge case (Transcribe przy placeholderze STT -> bezpieczny Error)")

    if include_local_stt_test:
        stt_port = port + 1
        async with running_local_server(stt_port, enable_stt=True):
            stt_info = await check_describe("127.0.0.1", stt_port)
            assert stt_info.asr == []
            await check_stt_placeholder_error("127.0.0.1", stt_port)
        print("[PASS] Tryb enable_stt=true: start bez crasha, asr=[], bezpieczny Error")

        with tempfile.TemporaryDirectory() as tmp_dir:
            opts = Path(tmp_dir) / "options.json"
            opts.write_text(
                '{"enable_tts": true, "tts_voice": "tomasz", "tts_speed": 1.15, '
                '"enable_stt": true, "debug_logging": true}',
                encoding="utf-8",
            )
            os.environ["POLSKI_GLOS_OPTIONS_PATH"] = str(opts)
            try:
                loaded = load_config()
                assert loaded.tts_voice == "tomasz"
                assert loaded.tts_speed == 1.15
                assert loaded.enable_stt is True
                assert loaded.debug_logging is True
            finally:
                os.environ.pop("POLSKI_GLOS_OPTIONS_PATH", None)
        print("[PASS] Konfiguracja z options.json + fallback środowiskowy")


async def _main() -> None:
    parser = argparse.ArgumentParser(description="Test klienta Wyoming dla Polski Głos")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=10200)
    parser.add_argument(
        "--spawn",
        action="store_true",
        help="Uruchom lokalny serwer testowy automatycznie na czas testów",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ADDON_ROOT / "tests",
        help="Katalog zapisu test_output.wav",
    )
    args = parser.parse_args()

    if args.spawn:
        async with running_local_server(args.port, enable_stt=False):
            await run_suite(
                "127.0.0.1",
                args.port,
                args.output_dir,
                include_local_stt_test=True,
            )
    else:
        await run_suite(
            args.host,
            args.port,
            args.output_dir,
            include_local_stt_test=False,
        )


def test_polski_glos_wyoming_e2e() -> None:
    """Pytest entrypoint running the full Wyoming server + client suite."""
    asyncio.run(
        _run_pytest_suite(),
    )


async def _run_pytest_suite() -> None:
    async with running_local_server(10291, enable_stt=False):
        await run_suite(
            "127.0.0.1",
            10291,
            ADDON_ROOT / "tests",
            include_local_stt_test=True,
        )


if __name__ == "__main__":
    asyncio.run(_main())
