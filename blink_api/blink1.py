from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import subprocess
from typing import Sequence

import anyio

from .models import NamedColor, NAMED_RGB, Rgb


@dataclass
class BlinkState:
    last_action: str | None = None
    last_rgb: Rgb | None = None
    last_named_color: NamedColor | None = None
    last_updated: datetime | None = None


class Blink1Tool:
    def __init__(self, *, tool_path: str, timeout_s: float, dry_run: bool) -> None:
        self._tool_path = tool_path
        self._timeout_s = timeout_s
        self._dry_run = dry_run
        self._lock = anyio.Lock()
        self.state = BlinkState()

    async def _run(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        cmd = [self._tool_path, *args]
        if self._dry_run:
            return subprocess.CompletedProcess(cmd, 0, stdout="DRY_RUN\n", stderr="")

        def _call() -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                timeout=self._timeout_s,
            )

        return await anyio.to_thread.run_sync(_call)

    async def off(self) -> str:
        async with self._lock:
            result = await self._run(["--off"])
            self.state.last_action = "off"
            self.state.last_rgb = None
            self.state.last_named_color = NamedColor.off
            self.state.last_updated = datetime.utcnow()
            return (result.stdout or "").strip()

    async def set_rgb(self, rgb: Rgb, *, fade_ms: int | None) -> str:
        async with self._lock:
            args: list[str] = ["--rgb", rgb.as_csv()]
            if fade_ms is not None:
                args = ["--fade", str(fade_ms), "--rgb", rgb.as_csv()]
            result = await self._run(args)
            self.state.last_action = "set_rgb"
            self.state.last_rgb = rgb
            self.state.last_named_color = None
            self.state.last_updated = datetime.utcnow()
            return (result.stdout or "").strip()

    async def set_named(self, color: NamedColor, *, fade_ms: int | None) -> str:
        if color is NamedColor.off:
            return await self.off()
        rgb_tuple = NAMED_RGB[color]
        assert rgb_tuple is not None
        rgb = Rgb(r=rgb_tuple[0], g=rgb_tuple[1], b=rgb_tuple[2])
        async with self._lock:
            args: list[str] = ["--rgb", rgb.as_csv()]
            if fade_ms is not None:
                args = ["--fade", str(fade_ms), "--rgb", rgb.as_csv()]
            result = await self._run(args)
            self.state.last_action = "set_named"
            self.state.last_rgb = rgb
            self.state.last_named_color = color
            self.state.last_updated = datetime.utcnow()
            return (result.stdout or "").strip()

    async def pulse(self, rgb: Rgb, *, on_ms: int, off_ms: int, count: int) -> None:
        for _ in range(count):
            await self.set_rgb(rgb, fade_ms=None)
            await anyio.sleep(on_ms / 1000)
            await self.off()
            await anyio.sleep(off_ms / 1000)

    async def list_devices(self) -> str:
        async with self._lock:
            result = await self._run(["--list"])
            self.state.last_action = "list_devices"
            self.state.last_updated = datetime.utcnow()
            return (result.stdout or "").strip()

