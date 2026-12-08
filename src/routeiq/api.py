"""FastAPI entry point with OpenAPI schema."""
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .routing import RoutingLimit
from .service import DATASETS, dashboard, locations_for, metadata, recommendations
from .assets import BODY_LIMIT, CSP, ROOT, asset
from . import __version__

class RouteBodyLimit:
    """Bound streamed and fixed-length bodies before schema decoding."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] != "/api/routes":
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > BODY_LIMIT:
                await JSONResponse({"detail": "Request exceeds 32 KiB"}, status_code=413)(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body"):
                break

        message = {"type": "http.request", "body": bytes(body)}
        body = None
        sent = False

        async def bounded_receive():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return message

        await self.app(scope, bounded_receive, send)


app = FastAPI(title="RouteIQ", version=__version__, docs_url="/swagger", redoc_url=None)
app.add_middleware(RouteBodyLimit)


class RouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    origin: str
    destination: str
    dataset: str = "kochi"
    vehicle: str = "Compact hatchback"
    profiles: list[str] = Field(default_factory=lambda: ["balanced", "fastest", "shortest"],
                                min_length=1, max_length=12)
    overrides: dict[str, float | str] = Field(default_factory=dict)
    soc: float = Field(default=100, ge=0, le=100)
    reserve: float = Field(default=10, ge=0, le=100)
    fuel_price: float = Field(default=100, gt=0)
    weights: dict[str, float] | None = None
    departure: str | None = None
    require_width: bool = False


@app.exception_handler(RequestValidationError)
async def invalid_request(_request, error):
    # Avoid reflecting user-supplied values, including non-finite JSON numbers.
    issues = [{"location": issue["loc"], "message": issue["msg"]} for issue in error.errors()]
    return JSONResponse(status_code=422, content={"detail": "Invalid route request", "issues": issues})


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(dashboard().replace('href="/api/datasets" id="api-link"', 'href="/docs" id="api-link"'), headers={"Content-Security-Policy": CSP})


@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
def reference():
    return HTMLResponse((ROOT / "api-docs.html").read_text(), headers={"Content-Security-Policy": CSP})


@app.get("/assets/{name}", include_in_schema=False)
def static_asset(name: str):
    try:
        content, media_type = asset(name)
    except KeyError as error:
        raise HTTPException(404, "Unknown asset") from error
    return Response(content, media_type=media_type, headers={"X-Content-Type-Options": "nosniff"})


@app.get("/api/locations/{dataset}")
def locations(dataset: str, q: str = ""):
    try:
        lookup = locations_for(dataset)
    except ValueError as error:
        raise HTTPException(404, "Unknown dataset") from error
    try:
        return lookup.search(q)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@app.get("/api/datasets")
def datasets():
    return list(DATASETS)


@app.get("/api/map/{dataset}")
def map_data(dataset: str):
    try:
        return metadata(dataset)
    except ValueError as error:
        raise HTTPException(404, str(error)) from error


@app.post("/api/routes")
def routes(body: RouteRequest):
    try:
        return recommendations(body.model_dump(exclude_none=True))
    except (ValueError, TypeError, OverflowError) as error:
        raise HTTPException(422, str(error)) from error
    except RoutingLimit as error:
        raise HTTPException(503, str(error)) from error
