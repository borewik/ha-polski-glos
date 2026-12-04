"""Entrypoint for the Polski Głos (Wyoming TTS/STT) Home Assistant add-on."""

import asyncio
from functools import partial
import logging
import sys

from wyoming.server import AsyncTcpServer

from app import __version__
from app.config import AddonConfig, load_config
from app.discovery import register_wyoming_discovery
from app.engines.stt_placeholder import SttPlaceholderEngine
from app.engines.tts_wilga import WilgaTtsEngine
from app.wyoming_server import PolskiGlosEventHandler

_LOGGER = logging.getLogger(__name__)


def configure_logging(debug: bool) -> None:
    """Configure root logger formatting and verbosity."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
        force=True,
    )


async def run_server(config: AddonConfig | None = None) -> None:
    """Initialize engines, register Supervisor discovery, and run the Wyoming server."""
    cfg = config or load_config()
    configure_logging(cfg.debug_logging)

    _LOGGER.info(
        "Uruchamianie Polski Głos v%s (enable_tts=%s, język=%s, głos=%s, enable_stt=%s, port=%d)",
        __version__,
        cfg.enable_tts,
        cfg.tts_language,
        cfg.tts_voice,
        cfg.enable_stt,
        cfg.port,
    )

    tts_engine: WilgaTtsEngine | None = None
    if cfg.enable_tts:
        tts_engine = WilgaTtsEngine(cfg)
        await tts_engine.warmup()
    else:
        _LOGGER.warning("Silnik TTS jest wyłączony (enable_tts=false)")

    stt_engine = SttPlaceholderEngine(enabled=cfg.enable_stt)
    await stt_engine.warmup()

    server = AsyncTcpServer(cfg.host, cfg.port)
    handler_factory = partial(
        PolskiGlosEventHandler,
        cfg,
        tts_engine,
        stt_engine,
    )

    await register_wyoming_discovery(cfg.port)
    _LOGGER.info("Serwer Wyoming nasłuchuje na tcp://%s:%d", cfg.host, cfg.port)
    try:
        await server.run(handler_factory)
    finally:
        _LOGGER.info("Zatrzymywanie serwera Polski Głos (Wyoming)...")


def main() -> None:
    """CLI entrypoint."""
    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
