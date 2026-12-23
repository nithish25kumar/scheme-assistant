"""The chat page. It serves static files and one JSON endpoint, and calls the MCP server for everything else.

Nothing is stored or logged about a person: their answers travel with each request and stay in their browser.
With an AI model set up, typed messages also go to that service, and the page says so.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import logging
import os
from pathlib import Path

import uvicorn
from mcp import Client
from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from . import ai
from .chat import TEXT, Conversation, Turn
from .search import index
from .server import mcp

STATIC = Path(__file__).parent / "static"
MAX_BODY = 16_000
log = logging.getLogger("scheme_assistant.web")
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


def _problem(code: int, lang: str = "en") -> JSONResponse:
    return JSONResponse({"error": TEXT["error"][lang == "ta"]}, status_code=code)


def visitor(request: Request) -> str:
    """Who to count a message against. Render sits behind Cloudflare, which sets cf-connecting-ip itself.
    Someone could fake these headers on another host; the daily spending limit holds either way."""
    h = request.headers
    return h.get("cf-connecting-ip") or h.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "")


async def chat(request: Request) -> JSONResponse:
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY:
            return _problem(413)
    try:
        turn = Turn.model_validate_json(body)
    except ValidationError:
        return _problem(400)

    async def call(tool: str, args: dict) -> dict:
        result = await request.app.state.mcp.call_tool(tool, args)
        if result.is_error:
            raise RuntimeError(f"{tool} failed")
        return result.structured_content or json.loads(result.content[0].text)

    lang = turn.state.lang
    try:
        return JSONResponse(await Conversation(call, turn.state, request.app.state.reader, visitor(request)).run(turn))
    except ValidationError:  # an answer outside the allowed range, such as an age of 900
        return _problem(400, lang)
    except Exception as e:
        log.error("Chat turn failed: %s", type(e).__name__)  # never the message itself
        return _problem(500, lang)


async def health(_: Request) -> JSONResponse:
    return JSONResponse({"ok": True})


class SafeStatic(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers.update({**HEADERS, "Cache-Control": "no-cache"})
        return response


@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    # Load the search model before the first visitor, not during their question.
    await run_in_threadpool(lambda: index().search("PM-KISAN"))
    app.state.reader = ai.from_env()
    async with Client(mcp) as client:
        app.state.mcp = client
        yield


app = Starlette(lifespan=lifespan, routes=[
    Route("/api/chat", chat, methods=["POST"]),
    Route("/health", health),
    Mount("/", SafeStatic(directory=STATIC, html=True)),
])


def main() -> None:
    ap = argparse.ArgumentParser(description="Serve the chat page.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = ap.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
