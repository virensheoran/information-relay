from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.auth import check_password, make_token, verify_token
from app.history import ChatHistory
from app.hub import ConnectionManager
from config import Settings, load_settings

BASE = Path(__file__).parent
COOKIE = "auth"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30

templates = Jinja2Templates(directory=str(BASE / "templates"))


def make_relay_handler(history: ChatHistory, hub: ConnectionManager):
    async def handler(text: str) -> None:
        message = history.add("bot", text)
        await hub.broadcast({"type": "message", **message.to_dict()})

    return handler


def _build_relay(settings: Settings):
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    from app.bot import TelegramRelay

    try:
        session = StringSession(settings.tg_session)
    except Exception as exc:
        raise RuntimeError(
            f"TG_SESSION is invalid ({exc}); run python -m app.login"
        ) from exc
    client = TelegramClient(session, settings.tg_api_id, settings.tg_api_hash)
    return TelegramRelay(client, settings.bot_username)


def create_app(settings: Settings | None = None, relay=None) -> FastAPI:
    settings = settings or load_settings()
    history = ChatHistory()
    hub = ConnectionManager()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.relay = relay if relay is not None else _build_relay(settings)
        app.state.relay.on_message = make_relay_handler(history, hub)
        await app.state.relay.start()
        try:
            yield
        finally:
            await app.state.relay.stop()

    app = FastAPI(title="Information", lifespan=lifespan)

    def authenticated(request: Request) -> bool:
        return verify_token(request.cookies.get(COOKIE, ""), settings.secret_key)

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        if authenticated(request):
            return templates.TemplateResponse(
                request,
                "chat.html",
                {"bot_username": settings.bot_username},
            )
        return templates.TemplateResponse(request, "login.html", {})

    @app.post("/login")
    async def login(request: Request, password: str = Form("")):
        if not check_password(password, settings.site_password):
            return templates.TemplateResponse(
                request,
                "login.html",
                {"error": "Wrong password. Try again."},
                status_code=401,
            )
        response = RedirectResponse("/", status_code=303)
        response.set_cookie(
            COOKIE,
            make_token(settings.secret_key),
            httponly=True,
            samesite="lax",
            max_age=COOKIE_MAX_AGE,
        )
        return response

    @app.get("/logout")
    async def logout():
        response = RedirectResponse("/", status_code=303)
        response.delete_cookie(COOKIE)
        return response

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        token = ws.cookies.get(COOKIE, "")
        if not verify_token(token, settings.secret_key):
            await ws.close(code=1008)
            return

        await hub.connect(ws)
        await ws.send_json(
            {
                "type": "history",
                "messages": [m.to_dict() for m in history.recent()],
            }
        )
        try:
            while True:
                data = await ws.receive_json()
                if data.get("type") != "send":
                    continue
                text = (data.get("text") or "").strip()
                if not text:
                    continue
                try:
                    await ws.app.state.relay.send(text)
                except Exception as exc:
                    await ws.send_json(
                        {"type": "error", "text": f"Message not sent: {exc}"}
                    )
                    continue
                message = history.add("user", text)
                await hub.broadcast({"type": "message", **message.to_dict()})
        except WebSocketDisconnect:
            pass
        finally:
            hub.disconnect(ws)

    app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
    return app
