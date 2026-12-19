from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import ValidationError

from app.policy import auth_caller
from app.schemas import ToolError, ToolRequest
from app.store import BASE_DIR, store
from app.tools import TOOL_DEFS, get_tool_specs


app = FastAPI(title="Alcovia Tool Layer")
FRONTEND_DIR = BASE_DIR / "frontend"

ERROR_STATUS = {
    "forbidden": 403,
    "not_found": 404,
    "invalid_request": 400,
    "needs_clarification": 400,
}


def _err(code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=ERROR_STATUS.get(code, 400),
        content={"ok": False, "error": {"code": code, "message": message}},
    )


def _format_validation_error(exc: ValidationError | RequestValidationError) -> str:
    # Keep error messages short and readable for a model reading them back.
    parts = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
        msg = err.get("msg", "invalid value")
        parts.append(f"{loc}: {msg}" if loc else msg)
    return "; ".join(parts) or "Invalid request payload."


@app.exception_handler(ToolError)
async def handle_tool_error(_: Request, exc: ToolError) -> JSONResponse:
    return _err(exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def handle_request_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
    return _err("invalid_request", _format_validation_error(exc))


@app.get("/")
def playground():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/styles.css")
def playground_css():
    return FileResponse(FRONTEND_DIR / "styles.css")


@app.get("/app.js")
def playground_js():
    return FileResponse(FRONTEND_DIR / "app.js")


@app.get("/tools")
def list_tools() -> dict:
    return {"tools": get_tool_specs()}


@app.post("/reset")
def reset_state() -> dict:
    store.reset(clear_log=True)
    return {"ok": True, "data": {"reset": True}}


@app.post("/tools/{tool_name}")
def call_tool(tool_name: str, req: ToolRequest):
    if tool_name not in TOOL_DEFS:
        raise ToolError("not_found", f"Unknown tool '{tool_name}'.")

    # Authenticate before checking args so invalid/spoofed callers can't probe the API.
    caller = auth_caller(store, req.caller_id, req.role)

    args_model, handler, _ = TOOL_DEFS[tool_name]
    try:
        parsed_args = args_model.model_validate(req.args)
    except ValidationError as exc:
        raise ToolError("invalid_request", _format_validation_error(exc))

    data = handler(store, caller, parsed_args)
    return {"ok": True, "data": data}
