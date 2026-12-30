"""How the three small servers listen: the local app (app.py), the phone
remote (remote.py) and the live server (live.py). What each answers is its
own.
"""

from __future__ import annotations

import http.server
import socketserver
import sys
from typing import Any


class SmallServer(http.server.ThreadingHTTPServer):
    """ThreadingHTTPServer without the reverse-DNS lookup at bind.

    HTTPServer.server_bind asks ``socket.getfqdn`` for the bound address
    only to fill ``server_name``, which nothing here reads -- and on some
    Windows DNS/VPN setups that lookup stalls startup for seconds. So the
    name is the address.
    """

    #: connections that may wait to be taken. Python's own five are fewer
    #: than the six a browser opens at once (and a room of people opens a
    #: link in the same moment), and Windows refuses the next
    request_queue_size = 128

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name = str(host)
        self.server_port = int(port)

    def handle_error(self, request: Any, client_address: Any) -> None:
        """A window that closed before its answer came is not an error, and
        Python would print a traceback in the terminal for each. Anything
        else is still printed."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)
