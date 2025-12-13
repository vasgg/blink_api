from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class NamedColor(str, Enum):
    red = "red"
    green = "green"
    blue = "blue"
    yellow = "yellow"
    purple = "purple"
    cyan = "cyan"
    white = "white"
    off = "off"


NAMED_RGB: dict[NamedColor, tuple[int, int, int] | None] = {
    NamedColor.red: (255, 0, 0),
    NamedColor.green: (0, 255, 0),
    NamedColor.blue: (0, 0, 255),
    NamedColor.yellow: (255, 255, 0),
    NamedColor.purple: (255, 0, 255),
    NamedColor.cyan: (0, 255, 255),
    NamedColor.white: (255, 255, 255),
    NamedColor.off: None,
}


class Rgb(BaseModel):
    r: int = Field(ge=0, le=255)
    g: int = Field(ge=0, le=255)
    b: int = Field(ge=0, le=255)

    def as_csv(self) -> str:
        return f"{self.r},{self.g},{self.b}"


class SetColorRequest(BaseModel):
    color: NamedColor | None = None
    rgb: Rgb | None = None
    fade_ms: int | None = Field(default=None, ge=0, le=60_000)

    @field_validator("rgb")
    @classmethod
    def _rgb_or_color(cls, value: Rgb | None, info):  # noqa: ANN001
        data = info.data
        if not data.get("color") and value is None:
            raise ValueError("either 'color' or 'rgb' is required")
        if data.get("color") and value is not None:
            raise ValueError("use either 'color' or 'rgb', not both")
        return value


class PulseRequest(BaseModel):
    rgb: Rgb
    on_ms: int = Field(default=250, ge=10, le=10_000)
    off_ms: int = Field(default=250, ge=10, le=10_000)
    count: int = Field(default=3, ge=1, le=100)


class BlinkResponse(BaseModel):
    ok: bool
    action: str
    detail: str | None = None


class Event(BaseModel):
    ts: datetime
    action: str
    request: dict[str, Any]
    ok: bool
    error: str | None = None


class EventListResponse(BaseModel):
    ok: bool = True
    events: list[Event]


class StateResponse(BaseModel):
    ok: bool = True
    last_action: str | None
    last_rgb: Rgb | None
    last_named_color: NamedColor | None
    last_updated: datetime | None


class DevicesResponse(BaseModel):
    ok: bool = True
    raw: str

