"""Check loss of native pong while synthetic telemetry continues."""
import asyncio
import json
import socket
import tempfile
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, WebSocket
from websockets.asyncio.client import connect

from src.authority import Authority
from src.pilot_socket import SOCKET_OPTIONS, serve_pilot, watchdog
from tests.test_authority import Sim
from tests.test_guidance import sample, INFO


async def check(folder):
    pilot = Authority(folder)
    sim = Sim()
    sim.values.update(stage=4, sas=False)
    pilot.bind(sim, "test", {"parts": [{"name": "liquidEngine.v2"}]})
    app = FastAPI()

    @app.websocket("/api/pilot")
    async def control(ws: WebSocket):
        await serve_pilot(ws, pilot)

    async def feed():
        ut = 0
        while True:
            row = sample(ut) if pilot.approved else sample(ut, 5, situation="pre_launch", met=0, thrust=0)
            pilot.sample(row, {}, INFO)
            ut += .2
            await asyncio.sleep(.2)

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        host = f"127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", **SOCKET_OPTIONS))
        task = asyncio.create_task(server.serve(sockets=[sock]))
        workers = [asyncio.create_task(job) for job in (feed(), watchdog(pilot))]
        try:
            while not server.started:
                await asyncio.sleep(.05)
            async with connect("ws://"+host+"/api/pilot", origin="http://"+host,
                               subprotocols=["asa-pilot-v1"], ping_interval=None, proxy=None) as client:
                for seq, action in enumerate(("arm", "activate", "approve", "guide"), 1):
                    frame = json.loads(await client.recv())
                    while action == "guide" and frame["observed"]["stage"] != 4:
                        frame = json.loads(await client.recv())
                    await client.send(json.dumps(dict(ticket=frame["ticket"], seq=seq, action=action,
                                                      value=True, mode="assist", checks=[True]*4)))
                await asyncio.sleep(.6)
                assert pilot.mode == "assist" and sim.sent
                start = time.monotonic()
                client.transport.pause_reading()
                try:
                    while pilot.owner and time.monotonic()-start < 1.6:
                        await asyncio.sleep(.025)
                    print("seconds", time.monotonic()-start, ascii(pilot.reason))
                    assert not pilot.owner and "Canal" in pilot.reason
                    assert all(sim.values[k] == 0 for k in ("pitch","yaw","roll"))
                finally:
                    client.transport.resume_reading()
        finally:
            for worker in workers:
                worker.cancel()
            server.should_exit = True
            await task


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(asyncio.wait_for(check(Path(folder)), 25))
