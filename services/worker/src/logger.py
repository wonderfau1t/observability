import json
import logging
import sys
from datetime import UTC, datetime

logger = logging.getLogger("worker")
logger.setLevel(logging.INFO)
logger.propagate = False
logger.addHandler(logging.StreamHandler(sys.stdout))


def log_event(event: str, **fields) -> None:
    record = {
        "timestamp": datetime.now(UTC).isoformat(timespec="microseconds"),
        "level": "INFO",
        "service": logger.name,
        "event": event,
        **fields,
    }
    logger.info(json.dumps(record, ensure_ascii=False))
