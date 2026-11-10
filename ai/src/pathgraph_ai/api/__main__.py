"""Run the API with JSON service events and Uvicorn access logs."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

import uvicorn

from pathgraph_ai.settings import settings

_STANDARD_FIELDS = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime"}


class ServiceEventFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        fields = {name: value for name, value in vars(record).items() if name not in _STANDARD_FIELDS}
        return json.dumps({
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
            **fields,
        })


def main() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(ServiceEventFormatter())
    logger = logging.getLogger("pathgraph_ai")
    logger.addHandler(handler)
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False
    # Render supplies PORT at runtime; local deployments keep the typed setting default.
    port = int(os.environ.get("PORT", settings.port))
    uvicorn.run("pathgraph_ai.api.service:app", host=settings.host, port=port)


if __name__ == "__main__":
    main()
