"""Configured application logging."""

from pathlib import Path
import sys

from loguru import logger


def _write_console(message: str) -> None:
    """Write log output safely when the terminal encoding lacks Unicode glyphs."""
    encoding = sys.stderr.encoding or "utf-8"
    safe_message = message.encode(encoding, errors="backslashreplace").decode(encoding)
    sys.stderr.write(safe_message)


def configure_logger(log_dir: Path | str = "logs", level: str = "INFO") -> None:
    """Configure readable console output and rotating file logs."""
    directory = Path(log_dir)
    directory.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.add(
        _write_console,
        level=level,
        colorize=sys.stderr.isatty(),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>",
    )
    logger.add(
        directory / "tibia-companion.log",
        level=level,
        rotation="5 MB",
        retention="7 days",
        encoding="utf-8",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} - {message}",
    )


__all__ = ["configure_logger", "logger"]
