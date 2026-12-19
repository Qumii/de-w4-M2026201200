"""Log faylı sübutdur: hesabatdakı bütün rəqəmlər logs/pipeline.log-dan götürülür."""
import logging
from . import config


def setup_logging(console: bool = True, level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("w4")
    if getattr(logger, "_w4_configured", False):
        return logger
    config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    fh = logging.FileHandler(config.LOG_FILE, encoding="utf-8")   # append rejimi
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    if console:  # Airflow-da console=False: task logu onsuz da root handler-dən gəlir
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        logger.addHandler(sh)
    logger.setLevel(level)
    logger._w4_configured = True
    return logger
