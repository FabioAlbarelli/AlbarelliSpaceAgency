"""ASA loopback API and compiled UI."""
import asyncio
from base64 import b64decode
from contextlib import asynccontextmanager
import re
import secrets

from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import asa, library
from .analysis import query_contracts, diagnose
from .collector import Collector


class Selection(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    mission: str = Field(pattern=r"^ASA-[0-9]{3,12}$")
    revision: str = Field(pattern=r"^[0-9]{2,8}$")


class Registration(Selection):
    vehicle: str = Field(default="", pattern=r"^[\w -]{0,70}$")
    description: str = Field(min_length=1, max_length=8000)


def create_app(root=asa.ROOT, token=None, shutdown=None):
    recorder = Collector()
    data = root/"telemetry"

    @asynccontextmanager
    async def lifespan(app):
        yield
        await asyncio.to_thread(recorder.finish)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.collector = recorder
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
            label += " · agrupado" if "-grupo-" in path.name else " · "+row["session"][:8]
            series.append(dict(id=uid, name=label, count=len(rows), mission=row["mission"]))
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
