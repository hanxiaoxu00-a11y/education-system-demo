"""控制台彩色日志和按天轮转的文件日志。"""
import logging
import os
import sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class ColorFormatter(logging.Formatter):
    COLORS = {"DEBUG": 34, "INFO": 32, "WARNING": 33, "ERROR": 31, "CRITICAL": 35}

    def format(self, record):
        message = super().format(record)
        color = self.COLORS.get(record.levelname)
        return f"\033[{color}m{message}\033[0m" if color else message


def get_log_level_from_env():
    value = os.getenv("LOG_LEVEL")
    if value is None:
        value = dotenv_values(ROOT / ".env").get("LOG_LEVEL")
    level = (value or "INFO").strip().upper()
    return getattr(logging, level) if level in ColorFormatter.COLORS else logging.INFO


def setup_logging():
    root = logging.getLogger()
    if any(handler.name == "platform.app" for handler in root.handlers):
        return

    level = get_log_level_from_env()
    log_dir = ROOT / "log"
    log_dir.mkdir(exist_ok=True)
    formatter = logging.Formatter(FORMAT, DATE_FORMAT)
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(ColorFormatter(FORMAT, DATE_FORMAT) if sys.stdout and sys.stdout.isatty() else formatter)

    def file_handler(filename, threshold):
        handler = TimedRotatingFileHandler(
            log_dir / filename, when="midnight", backupCount=7, encoding="utf-8"
        )
        handler.setFormatter(formatter)
        handler.setLevel(threshold)
        return handler

    general = file_handler("app.log", level)
    general.name = "platform.app"
    root.setLevel(level)
    console.setLevel(level)
    root.addHandler(console)
    root.addHandler(general)
    root.addHandler(file_handler("app_error.log", max(level, logging.ERROR)))
    logging.info("日志已启动，级别为 %s，目录为 %s", logging.getLevelName(level), log_dir)
