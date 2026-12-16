"""Server-rendered review of durable incidents in the local database."""

import os
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Event, Thread
from typing import Any, Literal

from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from evaluation.background import serve

from ..db import open_db
from ..telemetry import prune
from ..workflow import decide, report, work
from . import auth
from .api import api_router
from .auth import COOKIE, digest, sign_in
from .worker import Worker

ROOT = Path(__file__).parent


def create_app(db_path: Path) -> FastAPI:
    worker = Worker(db_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        with open_db(db_path) as db:
            prune(db)
        stop = Event()

        def retention() -> None:
            while not stop.wait(3600):
                with open_db(db_path) as db:
                    prune(db)

        cleaner = Thread(target=retention, daemon=True)
        thread = Thread(target=serve, args=(db_path, stop), daemon=True)
        async with worker.lifespan(app):
            cleaner.start()
            if os.getenv("EXTERNAL_BENCHMARK") != "1":
                thread.start()
            try:
                yield
            finally:
                stop.set()
                cleaner.join(timeout=2)
                if thread.is_alive():
                    thread.join(timeout=2)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(api_router(db_path, worker))
    templates = Jinja2Templates(directory=ROOT / "templates")
    bundle = ROOT / "console"
    if not bundle.is_dir():
        bundle = ROOT.parents[2] / "frontend" / "dist"
    templates.env.globals["has_console"] = (bundle / "index.html").is_file()
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

    def render(
        request: Request, name: str, status: int = 200, **context: Any
    ) -> Response:
        return templates.TemplateResponse(
            request=request,
            name=name,
            context=context,
            status_code=status,
            headers={
                "Cache-Control": "no-store",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
            },
        )

    def identity(request: Request) -> dict[str, str] | None:
        token = request.cookies.get(COOKIE, "")
        with open_db(db_path) as db:
            return auth.identity(db, token)

    def check_csrf(user: dict[str, str] | None, csrf: str) -> None:
        if user is None:
            raise HTTPException(
                401, "Your session expired. Sign in and reopen the incident."
            )
        if not secrets.compare_digest(user["csrf_hash"], digest(csrf)):
            raise HTTPException(
                403, "Refresh the incident before submitting a decision."
            )

    def resume(run_id: str) -> None:
        with open_db(db_path) as db:
            work(db, run_id)

    @app.exception_handler(HTTPException)
    async def error(request: Request, exc: HTTPException) -> Response:
        if request.url.path.startswith("/api/v1/"):
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        return render(request, "error.html", exc.status_code, message=exc.detail)

    @app.get("/login")
    def login(request: Request) -> Response:
        return render(request, "login.html")

    @app.post("/login")
    def authenticate(
        request: Request, username: str = Form(), password: str = Form()
    ) -> Response:
        if request.headers.get("origin") != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "Open the sign-in form on this server.")
        with open_db(db_path) as db:
            token = sign_in(
                db,
                username,
                password,
                request.client.host if request.client else "local",
            )
        if token is None:
            return render(
                request, "login.html", 401, message="Check your username and password."
            )
        response = RedirectResponse("/", 303)
        auth.set_cookie(request, response, token)
        return response

    @app.post("/logout")
    def logout(request: Request, csrf: str = Form()) -> Response:
        check_csrf(identity(request), csrf)
        with open_db(db_path) as db:
            auth.revoke(db, request.cookies[COOKIE])
        response = RedirectResponse("/login", 303)
        response.delete_cookie(COOKIE)
        return response

    @app.get("/")
    def index(request: Request) -> Response:
        user = identity(request)
        if user is None:
            return RedirectResponse("/login", 303)
        with open_db(db_path) as db:
            rows = db.execute("""SELECT r.id,r.scenario_id,
                CASE WHEN r.status='awaiting_approval' AND c.proposal_id IS NOT NULL THEN 'verifying'
                     WHEN r.status='awaiting_approval' AND d.choice='approve' THEN 'approved'
                     ELSE r.status END AS status, coalesce(json_extract(s.state_json,'$.job_id'),'Job unavailable') AS job
                FROM runs r LEFT JOIN resources s ON s.run_id=r.id AND s.kind='job' LEFT JOIN decisions d ON d.proposal_id=r.proposal_id
                LEFT JOIN receipts c ON c.proposal_id=r.proposal_id ORDER BY r.rowid DESC""").fetchall()
        return render(request, "index.html", user=user, runs=rows)

    @app.get("/runs/{run_id}")
    def detail(request: Request, run_id: str) -> Response:
        user = identity(request)
        if user is None:
            return RedirectResponse("/login", 303)
        with open_db(db_path) as db:
            try:
                result = report(db, run_id)
            except ValueError as exc:
                raise HTTPException(404, "Incident not found.") from exc
        return render(request, "incident.html", user=user, run=result)

    @app.post("/runs/{run_id}/decision")
    def decision(
        request: Request,
        run_id: str,
        background: BackgroundTasks,
        choice: Literal["approve", "reject"] = Form(),
        proposal_id: str = Form(),
        csrf: str = Form(),
    ) -> Response:
        user = identity(request)
        check_csrf(user, csrf)
        if user is None or user["role"] != "operator":
            raise HTTPException(403, "This decision requires an operator account.")
        with open_db(db_path) as db:
            try:
                decide(
                    db,
                    run_id,
                    proposal_id,
                    choice,
                    user["username"],
                    defer=True,
                    actor_id=user["id"],
                )
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
        if not worker.external:
            background.add_task(resume, run_id)
        return RedirectResponse(f"/runs/{run_id}", 303)

    if templates.env.globals["has_console"]:
        app.mount("/console", StaticFiles(directory=bundle, html=True), name="console")
    return app
