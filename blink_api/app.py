from __future__ import annotations

from collections import deque
from datetime import datetime, UTC
import logging

from fastapi import Depends, FastAPI, Header, HTTPException

from .auth import bearer_scheme, require_token
from .blink1 import Blink1Tool
from .config import load_settings
from .models import (
    BlinkResponse,
    DevicesResponse,
    Event,
    EventListResponse,
    PulseRequest,
    SetColorRequest,
    StateResponse,
)

logger = logging.getLogger("blink_api")


def create_app() -> FastAPI:
    settings = load_settings()

    app = FastAPI(
        title="Blink(1) API",
        version="0.1.0",
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url="/redoc" if settings.enable_docs else None,
        openapi_url="/openapi.json" if settings.enable_docs else None,
    )

    tool = Blink1Tool(
        tool_path=settings.blink1_tool_path,
        timeout_s=settings.command_timeout_s,
        dry_run=settings.dry_run,
    )
    events: deque[Event] = deque(maxlen=settings.events_maxlen)

    def _token_dep(
        bearer=Depends(bearer_scheme),  # noqa: B008
        x_api_token: str | None = Header(default=None, alias="X-API-Token"),
    ) -> None:
        return require_token(settings, bearer, x_api_token)

    @app.get("/healthz")
    async def healthz() -> dict[str, object]:
        return {"ok": True, "ts": datetime.now(UTC).isoformat() + "Z"}

    async def _record(action: str, request_payload: dict, ok: bool, error: str | None = None) -> None:
        events.append(
            Event(
                ts=datetime.now(UTC),
                action=action,
                request=request_payload,
                ok=ok,
                error=error,
            )
        )

    @app.get("/v1/state", response_model=StateResponse, dependencies=[Depends(_token_dep)])
    async def state() -> StateResponse:
        return StateResponse(
            last_action=tool.state.last_action,
            last_rgb=tool.state.last_rgb,
            last_named_color=tool.state.last_named_color,
            last_updated=tool.state.last_updated,
        )

    @app.get("/v1/events", response_model=EventListResponse, dependencies=[Depends(_token_dep)])
    async def list_events() -> EventListResponse:
        return EventListResponse(events=list(events))

    @app.get("/v1/devices", response_model=DevicesResponse, dependencies=[Depends(_token_dep)])
    async def devices() -> DevicesResponse:
        try:
            raw = await tool.list_devices()
            await _record("list_devices", {}, ok=True)
            return DevicesResponse(raw=raw)
        except Exception as exc:  # noqa: BLE001
            await _record("list_devices", {}, ok=False, error=str(exc))
            raise HTTPException(status_code=500, detail="blink1-tool failed") from exc

    @app.post("/v1/color", response_model=BlinkResponse, dependencies=[Depends(_token_dep)])
    async def set_color(req: SetColorRequest) -> BlinkResponse:
        try:
            if req.color is not None:
                detail = await tool.set_named(req.color, fade_ms=req.fade_ms)
                await _record("set_named", req.model_dump(), ok=True)
                return BlinkResponse(ok=True, action="set_named", detail=detail or None)
            assert req.rgb is not None
            detail = await tool.set_rgb(req.rgb, fade_ms=req.fade_ms)
            await _record("set_rgb", req.model_dump(), ok=True)
            return BlinkResponse(ok=True, action="set_rgb", detail=detail or None)
        except Exception as exc:  # noqa: BLE001
            await _record("set_color", req.model_dump(), ok=False, error=str(exc))
            raise HTTPException(status_code=500, detail="blink1-tool failed") from exc

    @app.post("/v1/off", response_model=BlinkResponse, dependencies=[Depends(_token_dep)])
    async def off() -> BlinkResponse:
        try:
            detail = await tool.off()
            await _record("off", {}, ok=True)
            return BlinkResponse(ok=True, action="off", detail=detail or None)
        except Exception as exc:  # noqa: BLE001
            await _record("off", {}, ok=False, error=str(exc))
            raise HTTPException(status_code=500, detail="blink1-tool failed") from exc

    @app.post("/v1/pattern/pulse", response_model=BlinkResponse, dependencies=[Depends(_token_dep)])
    async def pulse(req: PulseRequest) -> BlinkResponse:
        try:
            await tool.pulse(req.rgb, on_ms=req.on_ms, off_ms=req.off_ms, count=req.count)
            await _record("pulse", req.model_dump(), ok=True)
            return BlinkResponse(ok=True, action="pulse")
        except Exception as exc:  # noqa: BLE001
            await _record("pulse", req.model_dump(), ok=False, error=str(exc))
            raise HTTPException(status_code=500, detail="blink1-tool failed") from exc

    return app


app = create_app()
