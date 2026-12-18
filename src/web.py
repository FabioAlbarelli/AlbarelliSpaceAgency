"""ASA loopback API and compiled UI."""
import asyncio
import json
from uuid import uuid4
from base64 import b64decode
from contextlib import asynccontextmanager
import re
import os
import subprocess
import secrets

from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import asa, library
from .analysis import query_contracts, diagnose
from .collector import Collector
from .authority import Authority
from .pilot_socket import serve_pilot, watchdog
from . import conditions, forecasts
from .readiness import explorer_plan
from .intelligence import Inspections


def game_present():
    """Windows process hint only. Never inspect campaign or open game handles."""
    if os.name != "nt":
        return None
    try:
        command = os.path.join(os.environ["SystemRoot"], "System32", "tasklist.exe")
        result = subprocess.run([command, "/FI", "IMAGENAME eq KSP_x64.exe", "/FO", "CSV", "/NH"],
                                capture_output=True, timeout=3, creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode == 0 and result.stdout.strip():
            return b'"ksp_x64.exe"' in result.stdout.lower()
    except (KeyError, OSError, subprocess.TimeoutExpired):
        pass
    return None


class Selection(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    mission: str = Field(pattern=r"^ASA-[0-9]{3,12}$")
    revision: str = Field(pattern=r"^[0-9]{2,8}$")


class Registration(Selection):
    vehicle: str = Field(default="", pattern=r"^[\w -]{0,70}$")
    description: str = Field(min_length=1, max_length=8000)


class Observation(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    mission: str = Field(pattern=r"^ASA-[0-9]{3,12}$")
    session: str = Field(default="", pattern=r"^([a-f0-9]{32})?$")
    met: float | None = Field(default=None, allow_inf_nan=False)
    text: str = Field(min_length=1, max_length=4000)


def create_app(root=asa.ROOT, token=None, shutdown=None):
    data = root/"telemetry"
    pilot = Authority(data)
    inspections = Inspections(data/"inspections")
    recorder = Collector(pilot, inspections)

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(watchdog(pilot))
        try:
            yield
        finally:
            await asyncio.to_thread(recorder.finish)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.collector = recorder
    forecasts.routes(app, data)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    def allowed(req):
        origin = req.headers.get("origin")
        return not origin or origin == "http://" + req.headers.get("host", "")

    @app.middleware("http")
    async def local(req: Request, call_next):
        if not allowed(req) or (req.method == "POST" and req.headers.get("x-asa") != "1"):
            return Response(status_code=403)
        response = await call_next(req)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/game")
    def game():
        return {"present": game_present()}

    @app.get("/api/health")
    def health():
        return {"service": "ASA", "version": asa.VERSION}

    @app.post("/api/shutdown")
    def close(req: Request):
        if not shutdown or not token or not secrets.compare_digest(req.headers.get("x-instance", ""), token):
            raise HTTPException(403)
        shutdown()
        return {"stopping": True}

    @app.get("/api/logo")
    def flag():
        return Response(b64decode((root/"assets/ASA_Flag.png.b64").read_bytes()), media_type="image/png")

    @app.get("/api/library")
    def index():
        groups, errors = library.series(data)
        files = library.documents(root)
        docs = [{"id": uid, "name": path.relative_to(root).as_posix()} for uid, path in files.items()]
        missions = sorted({p.stem for p in files.values() if re.fullmatch(r"ASA-[0-9]{3,}", p.stem)
                           and p.suffix == ".md"})
        series = []
        for uid, (path, rows) in groups.items():
            row = rows[0]
            label = f"{row['mission']} · {row['vessel']} {row.get('revision','')}"
            correspondence = {"687d7a87ead3431f80d8239d09f29efd": "ASA-008",
                              "fd182f6a5d294a4fb55b2c4e162d58bb": "ASA-010"}
            if row["session"] in correspondence:
                label += " · corresponde a " + correspondence[row["session"]]
            label += " · agrupado" if "-grupo-" in path.name else " · "+row["session"][:8]
            series.append(dict(id=uid, name=label, count=len(rows), mission=row["mission"],
                               airborne=any(r.get("situation") == "flying" for r in rows)))
        return dict(flights=series, docs=docs, missions=missions, errors=errors)

    @app.get("/api/flights/{uid}")
    def replay(uid: str):
        entry = library.series(data)[0].get(uid)
        if not entry:
            raise HTTPException(404, "Atualize o catálogo")
        rows = entry[1]
        stats, messages = diagnose(rows)
        return dict(rows=rows, stats=stats, messages=messages)

    @app.get("/api/docs/{uid}")
    def document(uid: str):
        path = library.documents(root).get(uid)
        if not path:
            raise HTTPException(404)
        return Response(path.read_bytes(), media_type="text/html" if path.suffix == ".html" else "text/plain",
                        headers={"Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'"})

    @app.post("/api/register", status_code=201)
    def register(details: Registration):
        try:
            return {"id": library.register(root, details)}
        except FileExistsError:
            raise HTTPException(409, "Ficha já cadastrada")
        except OSError:
            raise HTTPException(400, "Não foi possível salvar a ficha")

    @app.post("/api/start")
    def start(selection: Selection):
        try:
            recorder.start(selection.mission, "Rev. "+selection.revision)
        except BlockingIOError:
            raise HTTPException(409, "Já existe um coletor ativo")
        return recorder.snapshot()

    @app.post("/api/stop")
    def stop():
        recorder.finish()
        return recorder.snapshot()

    notes = data/"observations"

    @app.post("/api/notes", status_code=201)
    def add_note(note: Observation):
        item = dict(**note.model_dump(), utc=asa.now())
        try:
            notes.mkdir(parents=True, exist_ok=True)
            with (notes/f"{note.mission}_{uuid4().hex}.json").open("x", encoding="utf8") as file:
                json.dump(item, file, ensure_ascii=False)
        except OSError:
            raise HTTPException(500, "Falha ao salvar observação")
        return item

    @app.get("/api/notes/{mission}")
    def history(mission: str):
        if not re.fullmatch("ASA-[0-9]{3,12}", mission):
            raise HTTPException(422)
        items = []
        for path in notes.glob(mission+"_*.json"):
            if path.is_symlink():
                continue
            try:
                item = json.loads(path.read_text(encoding="utf8"))
                utc = item.pop("utc")
                entry = Observation.model_validate(item)
                if entry.mission == mission and isinstance(utc, str):
                    items.append(dict(**entry.model_dump(), utc=utc))
            except (KeyError, TypeError, ValueError, AttributeError, OSError):
                continue
        return sorted(items, key=lambda item: item["utc"], reverse=True)

    @app.get("/api/readiness/asa-011")
    def readiness(periapsis: float = 30000., buffer: float = 0.):
        try:
            return explorer_plan(periapsis, buffer)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/api/inspection")
    def inspection():
        return inspections.snapshot()

    @app.post("/api/inspection")
    def inspect_now(height: float = 0, latitude: float = 0, longitude: float = 0, detailed: bool = False):
        if not (-1e8 <= height <= 1e10 and -90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise HTTPException(422)
        if not inspections.request(height, latitude, longitude, detailed):
            raise HTTPException(409, "Aguarde a coleta ou a inspeção atual")
        return {"accepted": True}

    @app.get("/api/conditions")
    def read_conditions():
        return conditions.load(data)

    @app.post("/api/conditions")
    def write_conditions(items: list[conditions.Condition]):
        if len(items)>100:
            raise HTTPException(422)
        conditions.save(data, items)
        return items

    @app.get("/api/parts")
    def parts():
        return {"session": pilot.session, "parts": recorder.parts if pilot.fresh() else None}

    @app.websocket("/api/pilot")
    async def pilot_ws(ws: WebSocket):
        await serve_pilot(ws, pilot)

    @app.get("/api/contracts")
    def contracts():
        try:
            return {**query_contracts(), "utc": asa.now()}
        except Exception as exc:
            raise HTTPException(503, "kRPC indisponível · "+type(exc).__name__)

    @app.websocket("/api/live")
    async def live(ws: WebSocket):
        if not allowed(ws):
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            while True:
                await ws.send_json(recorder.snapshot())
                try:
                    await asyncio.wait_for(ws.receive_text(), .15)
                except asyncio.TimeoutError:
                    pass
        except (WebSocketDisconnect, OSError):
            return

    dist = root/"frontend/dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
