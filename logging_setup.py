import logging
import logging.handlers
import os
import sys


def setup_logger(name: str = "pochta") -> logging.Logger:
    logger = logging.getLogger("pochta")
    if logger.handlers:
        return logging.getLogger(name)

    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    os.makedirs("data", exist_ok=True)
    file_handler = logging.FileHandler("data/server.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    try:
        if sys.platform.startswith("linux"):
            syslog_handler = logging.handlers.SysLogHandler(
                address="/dev/log",
                facility=logging.handlers.SysLogHandler.LOG_DAEMON,
            )
        else:
            syslog_handler = logging.handlers.SysLogHandler(
                address=("localhost", 514),
                facility=logging.handlers.SysLogHandler.LOG_DAEMON,
            )
        syslog_handler.setFormatter(formatter)
        logger.addHandler(syslog_handler)
    except OSError:
        pass

    return logging.getLogger(name)
