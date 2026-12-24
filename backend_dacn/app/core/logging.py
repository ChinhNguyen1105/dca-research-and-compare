import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_LOG_DIR = BASE_DIR / "logs"

LOGGER_NAME = "ip_dca"

LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | "
    "%(name)s | %(message)s"
)

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

MAX_LOG_SIZE = 5 * 1024 * 1024
BACKUP_COUNT = 5


def setup_logging(
    log_level: str | int = "INFO",
    log_file: str | Path | None = None,
) -> logging.Logger:
    """
    Configure centralized application logging.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file: Optional custom log file path.

    Returns:
        Configured application logger.
    """

    if isinstance(log_level, str):
        resolved_level = getattr(
            logging,
            log_level.strip().upper(),
            None,
        )

        if not isinstance(resolved_level, int):
            raise ValueError(f"Invalid logging level: {log_level}")
    else:
        resolved_level = log_level

        if not isinstance(resolved_level, int):
            raise ValueError("log_level must be a string or integer.")

    if log_file is None:
        log_path = DEFAULT_LOG_DIR / "app.log"
    else:
        log_path = Path(log_file)

        if not log_path.is_absolute():
            log_path = BASE_DIR / log_path

    log_path = log_path.resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(resolved_level)
    logger.propagate = False

    # Remove existing handlers to prevent duplicate log entries.
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        fmt=LOG_FORMAT,
        datefmt=DATE_FORMAT,
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(resolved_level)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        filename=log_path,
        maxBytes=MAX_LOG_SIZE,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(resolved_level)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """
    Get a logger belonging to the application namespace.

    Examples:
        get_logger()
        get_logger("datasets")
        get_logger("workers.experiment")
    """

    if name is None or not name.strip():
        return logging.getLogger(LOGGER_NAME)

    normalized_name = name.strip().strip(".")

    if normalized_name == LOGGER_NAME:
        return logging.getLogger(LOGGER_NAME)

    if normalized_name.startswith(f"{LOGGER_NAME}."):
        return logging.getLogger(normalized_name)

    return logging.getLogger(f"{LOGGER_NAME}.{normalized_name}")
