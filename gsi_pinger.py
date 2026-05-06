"""gsi_pinger is used by the MainApp to ping CSGO for data in the form of a
snapshot of the round being spectated, for use by the predictive model.
This is done through the use of its Gamestate Intergration functionality."""

import json
import logging
from http.server import BaseHTTPRequestHandler, HTTPServer

import config

logger = logging.getLogger(__name__)


def pingerfunc():

    """Opens a temporary HTTP server, receives one GSI snapshot from CS:GO,
    closes the server, and returns the snapshot dict (or None on failure)."""

    snapshot_holder = [None]  # mutable container so the inner class can write to it

    class GSIServer(HTTPServer):
        def __init__(self, server_address, token, RequestHandler):
            self.auth_token = token
            super(GSIServer, self).__init__(server_address, RequestHandler)

    class RequestHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            body = self.rfile.read(length).decode("utf-8")
            payload = json.loads(body)

            if not self._authenticate(payload):
                logger.debug("Rejected unauthenticated GSI payload")
                return

            snapshot_holder[0] = payload
            # Raise to unblock serve_forever(); caught below.
            raise SystemExit

            # (unreachable — response headers intentionally omitted because
            # CS:GO does not require a well-formed HTTP response here)

        def _authenticate(self, payload):
            return (
                "auth" in payload
                and "token" in payload["auth"]
                and payload["auth"]["token"] == self.server.auth_token
            )

        def log_message(self, format, *args):  # suppress per-request stderr noise
            logger.debug("GSI request: %s", format % args)

    server = GSIServer(
        (config.GSI_HOST, config.GSI_PORT),
        config.GSI_AUTH_TOKEN,
        RequestHandler,
    )
    try:
        server.serve_forever()
    except SystemExit:
        pass
    except Exception:
        logger.exception("Unexpected error in GSI server")
    finally:
        server.server_close()

    return snapshot_holder[0]
