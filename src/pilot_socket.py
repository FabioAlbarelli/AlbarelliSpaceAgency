"""Origin-bound, per-WebSocket command transport. No RPC objects on the wire."""
import asyncio
import json

from fastapi import WebSocket, WebSocketDisconnect
from uvicorn.protocols.websockets.websockets_impl import WebSocketProtocol

from .authority import Peer


class SupervisedSocket(WebSocketProtocol):
    """Bound the close handshake after a missing native pong on loopback."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.close_timeout = .05


SOCKET_OPTIONS = dict(ws=SupervisedSocket, ws_ping_interval=.3, ws_ping_timeout=.9)


async def watchdog(pilot):
    while True:
        await asyncio.sleep(.15)
        await asyncio.to_thread(pilot.drive)


async def serve_pilot(ws: WebSocket, pilot):
    host = ws.headers.get("host", "")
    protocol = "asa-pilot-v1"
    if (not ws.client or ws.client.host not in ("127.0.0.1", "::1")
            or host.split(":")[0] not in ("127.0.0.1", "localhost")
            or ws.headers.get("origin") != "http://"+host
            or protocol not in ws.scope["subprotocols"]):
        await ws.close(code=1008)
        return
    peer = Peer()
    await ws.accept(subprotocol=protocol)
    try:
        while True:
            frame = await asyncio.to_thread(pilot.view, peer)
            await ws.send_json(frame)
            try:
                text = await asyncio.wait_for(ws.receive_text(), .3)
            except asyncio.TimeoutError:
                continue
            if len(text)>1024:
                await ws.close(code=1009)
                return
            await asyncio.to_thread(pilot.command, peer, json.loads(text))
    except (WebSocketDisconnect, OSError, ValueError, KeyError):
        pass
    finally:
        await asyncio.shield(asyncio.to_thread(pilot.lost, peer))
