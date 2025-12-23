from __future__ import annotations

import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
import contextvars


def get_documents_dir() -> Path:
    home = Path.home()
    for p in (home / "Documents", home / "Документы", home):
        if p.exists() and p.is_dir():
            return p
    return home


operation_id_var = contextvars.ContextVar("operation_id", default="-")
user_var = contextvars.ContextVar("user", default="-")


class ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.operation_id = operation_id_var.get()
        record.user = user_var.get()
        return True


class DemoAdapter(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        extra = kwargs.get("extra", {})
        extra.setdefault("component", self.extra.get("component", "core"))
        kwargs["extra"] = extra
        return msg, kwargs


def setup_logging() -> tuple[logging.Logger, Path]:
    docs = get_documents_dir()
    log_dir = docs / "LoggingDemoLogs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("LoggingDemo")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    logger.propagate = False

    fmt = (
        "%(asctime)s.%(msecs)03d | %(levelname)-8s | %(name)s | "
        "op=%(operation_id)s user=%(user)s comp=%(component)s | "
        "%(message)s"
    )
    formatter = logging.Formatter(fmt, "%Y-%m-%d %H:%M:%S")

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.DEBUG)
    ch.setFormatter(formatter)

    fh = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=200_000,
        backupCount=5,
        encoding="utf-8",
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(formatter)

    th = TimedRotatingFileHandler(
        log_dir / "app_timed.log",
        when="midnight",
        backupCount=7,
        encoding="utf-8",
    )
    th.setLevel(logging.INFO)
    th.setFormatter(formatter)

    cf = ContextFilter()
    for h in (ch, fh, th):
        h.addFilter(cf)
        logger.addHandler(h)

    return DemoAdapter(logger, {"component": "demo"}), log_dir


def demo_all_methods(log: logging.Logger, log_dir: Path) -> None:
    operation_id_var.set("OP-" + str(int(time.time())))
    user_var.set(os.getenv("USERNAME") or os.getenv("USER") or "unknown")

    log.debug("DEBUG message with path=%s", log_dir)
    log.info("INFO message")
    log.warning("WARNING value=%d", 42)
    log.error("ERROR without exception")
    log.critical("CRITICAL condition")

    log.log(logging.INFO, "LOG(level) message")

    try:
        10 / 0
    except Exception:
        log.exception("EXCEPTION via exception()")

    try:
        int("abc")
    except ValueError:
        log.error("ERROR with exc_info", exc_info=True)

    log.info("INFO with extra fields", extra={"component": "payments"})

    x = 7
    log.info(f"INFO via f-string x={x}")

    token = operation_id_var.set("OP-NESTED-001")
    try:
        log.info("INFO inside nested scope")
    finally:
        operation_id_var.reset(token)

    log.info("INFO finished")


def main() -> None:
    log, log_dir = setup_logging()
    demo_all_methods(log, log_dir)
    print(log_dir)


if __name__ == "__main__":
    main()

