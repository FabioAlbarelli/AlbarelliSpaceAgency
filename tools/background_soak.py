"""Real-time offline acceptance. Run python -m tools.background_soak after building frontend."""
import asyncio
import socket
import json
import argparse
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


async def main(data, mode):
    app = FastAPI()
    sim = Sim()
    sim.values.update(stage=5, throttle=0, sas=False)
    pilot = Authority(data)
    pilot.bind(sim, "test", {"parts":[{"name":"liquidEngine.v2"}]})
    start = time.monotonic()
    guided = None
    drops = 0
    frames = 0

    async def feed():
        nonlocal frames, guided
        while True:
            row = sample(time.monotonic()-start, 5, situation="pre_launch", met=0,
                         thrust=0, throttle=0, version=VERSION)
            if pilot.approved:
                sim.values["stage"] = 4
                row = sample(time.monotonic()-start, version=VERSION)
            if pilot.mode != "observer":
                if guided is None:
                    guided = time.monotonic()
                if time.monotonic()-guided > 315:
                    sim.values["sas"] = True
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
                if guided and pilot.state == ACTIVE and drops == 0 and time.monotonic()-guided > 6:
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
            run = await asyncio.to_thread(subprocess.run, ["node", "-e", BROWSER, url, mode],
                                          cwd="frontend", timeout=345)
            print("seconds", time.monotonic()-start, "frames", frames, "drops", drops,
                  "reason", ascii(pilot.reason), "writes", len(sim.sent))
            assert run.returncode == 0
            events = [json.loads(line) for line in pilot.journal.path.read_text(encoding="utf8").splitlines()]
            releases = [e for e in events if e["command"] == "release"]
            print("cycles", sum(e["command"]=="guidance" for e in events))
            assert drops >= 1 and len(sim.sent)>3000 and pilot.state == RELEASED
            assert any(key == "throttle" for key, _ in sim.sent) == (mode == "auto")
            assert len(releases)==2 and "SAS" in releases[0]["reason"]
            assert releases[0]["trigger"] == "sas"
            assert [e["command"] for e in events if e["command"] in ("arm","activate","guide","release")] == [
                "arm", "activate", "guide", "release", "arm", "activate", "release"]
            assert releases[1]["trigger"]=="escape"
            assert all(sim.values[k]==0 for k in ("pitch","yaw","roll"))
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
    const page = await (await browser.newContext()).newPage();
    page.on('pageerror', console.error);
    await page.clock.install();
    await page.goto(process.argv[1]);
    const click = text => page.getByText(text,{exact:true}).first().click({timeout:5000});
    await click('Pilotagem');
    await click('Armar controle');
    await click('Ativar controle');
    for(const box of await page.locator('.requirements input[type=checkbox]').all()) await box.check();
    await click('Confirmar GO do comandante');
    await page.getByText(/GO registrado na sessão/).waitFor({timeout:5000});
    await page.waitForTimeout(750); // Wait for the simulated stage change and remount.
    const auto = process.argv[2] === 'auto';
    const active = page.getByText(auto ? /Backend · Automático/ : /Backend · Assistido/);
    await page.getByLabel('Modo de ascensão').selectOption(process.argv[2]);
    await page.getByText(auto ? /Autorizar Automático/ : /Autorizar Assistido/).click();
    await active.waitFor({timeout:5000});

    const dev = await page.context().newCDPSession(page);
    const {windowId} = await dev.send('Browser.getWindowForTarget');
    const other = await page.context().newPage();
    const win = await browser.newPage();
    await page.bringToFront();
    await click('Voo');
    await page.getByText(/Orientação ativa/).click();

    await page.clock.pauseAt(new Date(await page.evaluate(()=>Date.now())+1000));
    const start = performance.now();
    let n = 0;
    while(performance.now()-start < 301000) {
      await other.bringToFront();
      await win.bringToFront();
      await page.bringToFront();
      await dev.send('Browser.setWindowBounds',{windowId,bounds:{windowState:'minimized'}});
      await dev.send('Page.setWebLifecycleState',{state:'frozen'});
      await new Promise(resolve=>setTimeout(resolve, 7000));
      await dev.send('Page.setWebLifecycleState',{state:'active'});
      await dev.send('Browser.setWindowBounds',{windowId,bounds:{windowState:'normal'}});
      n++;
      if(!await active.isVisible())
        throw Error(await page.locator('.authority').innerText());
    }
    console.log('active ms', performance.now()-start, 'rounds',n);
    await page.clock.resume();
    await page.locator('.authority').getByText(/SAS ligado no KSP · orientação cancelada/).waitFor({timeout:20000});
    await click('Armar controle');
    await click('Ativar controle');
    await page.getByText('CONTROLE REMOTO ATIVO',{exact:true}).waitFor();
    await page.keyboard.press('Escape');
    await page.getByText('CONTROLE LIBERADO AO JOGADOR',{exact:true}).first().waitFor();
  } finally { await browser.close(); }
})().catch(e=>{console.error(e); process.exitCode=1});
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("assist", "auto"), default="auto")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(main(Path(folder), args.mode))
