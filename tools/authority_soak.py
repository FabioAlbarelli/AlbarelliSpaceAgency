"""Real-time offline acceptance. Run python -m tools.authority_soak after building frontend."""
import asyncio
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from src.asa import VERSION
from src.authority import Authority, ACTIVE, RELEASED
from src.pilot_socket import SOCKET_OPTIONS, serve_pilot, watchdog
from tests.test_authority import Sim
from tests.test_guidance import sample, INFO


async def main(data):
    app = FastAPI()
    sim = Sim()
    sim.values.update(stage=5, throttle=0)
    pilot = Authority(data)
    pilot.bind(sim, "test", {})
    start = time.monotonic()
    drops = 0
    frames = 0

    async def feed():
        nonlocal frames
        while True:
            row = sample(time.monotonic()-start, 5, situation="pre_launch", met=0,
                         thrust=0, throttle=0, version=VERSION)
            pilot.sample(row, {}, INFO)
            frames += 1
            await asyncio.sleep(.2)

    @app.websocket("/api/pilot")
    async def control(ws: WebSocket):
        await serve_pilot(ws, pilot)

    @app.websocket("/api/live")
    async def live(ws: WebSocket):
        nonlocal drops
        await ws.accept()
        try:
            while True:
                if pilot.state == ACTIVE and time.monotonic()-start > 6+30*drops:
                    drops += 1
                    await ws.close()
                    return
                await ws.send_json(dict(seq=frames, running=True, recording=True, events=[],
                                        status="Sim", row=pilot.row))
                await asyncio.sleep(.15)
        except WebSocketDisconnect:
            pass

    app.mount("/", StaticFiles(directory="frontend/dist", html=True))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", **SOCKET_OPTIONS))
        task = asyncio.create_task(server.serve(sockets=[sock]))
        workers = [asyncio.create_task(job) for job in (feed(), watchdog(pilot))]
        try:
            while not server.started:
                await asyncio.sleep(.05)
            run = await asyncio.to_thread(subprocess.run, ["node", "-e", BROWSER, url],
                                          cwd="frontend", timeout=345)
            print("seconds", time.monotonic()-start, "frames", frames, "drops", drops,
                  "reason", ascii(pilot.reason), "writes", sim.sent)
            run.check_returncode()
            assert drops >= 10 and not sim.sent and pilot.state == RELEASED
            assert [r["command"] for r in reversed(pilot.journal.recent)] == [
                "arm", "activate", "approve", "release"]
        finally:
            for worker in workers:
                worker.cancel()
            server.should_exit = True
            await task


BROWSER = """
const {chromium} = require('playwright');
(async()=>{
  const browser = await chromium.launch({channel:'msedge'});
  try {
    const page = await browser.newPage();
    page.on('pageerror', console.error);
    await page.goto(process.argv[1]);
    const click = text => page.getByText(text,{exact:true}).first().click({timeout:5000});
    await click('Pilotagem');
    await click('Armar controle');
    await click('Ativar controle');
    for(const box of await page.locator('.requirements input[type=checkbox]').all()) await box.check();
    await click('Confirmar GO do comandante');
    await page.getByText(/GO registrado na sessão/).waitFor({timeout:5000});
    const start = performance.now();
    while(performance.now()-start < 301000) {
      await page.waitForTimeout(500);
      if(!await page.getByText('CONTROLE REMOTO ATIVO',{exact:true}).isVisible())
        throw Error(await page.locator('.authority').innerText());
    }
    console.log('active ms', performance.now()-start);
    await page.keyboard.press('Escape');
    await page.getByText('CONTROLE LIBERADO AO JOGADOR',{exact:true}).first().waitFor();
  } finally { await browser.close(); }
})().catch(e=>{console.error(e); process.exitCode=1});
"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(main(Path(folder)))
