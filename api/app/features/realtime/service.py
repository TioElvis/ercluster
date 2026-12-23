"""In-process fan-out of live events to the open sockets.

Single process only: several workers would need a shared pub/sub behind the
same ``broadcast``.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Protocol
from uuid import UUID

# Open sockets per student (tabs and devices), and the longest a single client
# may stall a broadcast before being dropped.
MAX_CONNECTIONS_PER_USER = 5
_SEND_TIMEOUT = 5.0


class Socket(Protocol):
    async def accept(self) -> None: ...

    async def send_text(self, data: str) -> None: ...


class ConnectionManager:
    def __init__(self) -> None:
        self._active: dict[Socket, UUID] = {}

    async def connect(self, socket: Socket, user_id: UUID) -> bool:
        """Accept the socket, or return False over the per-student cap."""
        if list(self._active.values()).count(user_id) >= MAX_CONNECTIONS_PER_USER:
            return False
        await socket.accept()
        self._active[socket] = user_id
        return True

    def disconnect(self, socket: Socket) -> None:
        self._active.pop(socket, None)

    async def broadcast(self, event_type: str, data: dict[str, Any]) -> None:
        """Send to everyone in parallel; drop whoever errors or stalls."""
        payload = json.dumps({"type": event_type, "data": data}, default=str)

        async def send(socket: Socket) -> None:
            try:
                await asyncio.wait_for(socket.send_text(payload), timeout=_SEND_TIMEOUT)
            except Exception:  # noqa: BLE001 - any failure means the socket is gone
                self.disconnect(socket)

        await asyncio.gather(*(send(socket) for socket in list(self._active)))


manager = ConnectionManager()
