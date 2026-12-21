"""Keep the search term out of the web server's access log.

uvicorn writes one access-log line per request, including the full path and query
string, so ``GET /?name=<what the user typed>`` would record the search term. The spec
says the search term is never logged (AC-17): a patient name typed by mistake must
never be kept. This filter removes the query string from those lines.
"""

from __future__ import annotations

import logging

ACCESS_LOGGER = "uvicorn.access"
# uvicorn formats its access line as: '%s - "%s %s HTTP/%s" %d'
# with args (client address, method, path with query string, HTTP version, status).
_PATH_ARG = 2


class StripQueryString(logging.Filter):
    """Removes everything from '?' onward in the path of an access-log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) > _PATH_ARG:
            path = args[_PATH_ARG]
            if isinstance(path, str):
                record.args = (
                    *args[:_PATH_ARG],
                    path.split("?", 1)[0],
                    *args[_PATH_ARG + 1 :],
                )
        return True


def install_access_log_filter() -> None:
    """Add the filter to uvicorn's access logger once (safe to call repeatedly)."""
    logger = logging.getLogger(ACCESS_LOGGER)
    if not any(isinstance(f, StripQueryString) for f in logger.filters):
        logger.addFilter(StripQueryString())
