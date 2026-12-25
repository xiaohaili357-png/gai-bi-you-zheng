"""Read-only stdio MCP server for gbyz verify (Python standard library only).

Run ``gbyz-mcp`` or ``python -m gbyz.mcp_server`` and connect an MCP client
over stdin/stdout. The server exposes one tool, ``gbyz_verify``. It reads
snapshot/contract files and never writes an EDA project or modifies evidence.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import __version__
from .cli import _error_kind, render_text
from .contract import load_contract
from .report import build_provenance, render_markdown
from .snapshot import load_snapshot
from .verify import EXIT_CODES, verify_snapshots


PROTOCOL_VERSION = "2024-11-05"
TOOL_NAME = "gbyz_verify"

TOOL = {
    "name": TOOL_NAME,
    "description": (
        "改必有证：对改前/改后的 EasyEDA 网表快照按契约验收（只读）。"
        "返回 PASS/FAIL/UNVERIFIED 与退出码 0/1/2；契约/文件错误返回退出码 3 的结构化错误。"
        "Use this after an EDA change when you need an independent contract check, "
        "not a DRC/ERC or a claim of circuit correctness."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "before": {"type": "string", "description": "改前官方网表响应或规范化快照 JSON 路径"},
            "after": {"type": "string", "description": "改后官方网表响应或规范化快照 JSON 路径"},
            "contract": {"type": "string", "description": "gbyz.contract.v0 契约 JSON 路径"},
            "output_format": {
                "type": "string",
                "enum": ["md", "json", "text"],
                "default": "md",
                "description": "报告格式；默认 Markdown",
            },
        },
        "required": ["before", "after", "contract"],
        "additionalProperties": False,
    },
    "annotations": {
        "title": "改必有证 · 契约验收（只读）",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
}


def _tool_result(text: str, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def call_verify(arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute the read-only verify tool and return an MCP call result."""
    if not isinstance(arguments, dict):
        return _tool_result("ERROR[invalid_arguments]: arguments must be an object", True)
    fmt = arguments.get("output_format", "md")
    if fmt not in ("md", "json", "text"):
        return _tool_result("ERROR[invalid_arguments]: output_format must be md|json|text", True)
    missing = [k for k in ("before", "after", "contract") if not isinstance(arguments.get(k), str)]
    if missing:
        return _tool_result(
            "ERROR[invalid_arguments]: missing string field(s): " + ", ".join(missing), True
        )

    before_path, after_path, contract_path = (
        arguments["before"], arguments["after"], arguments["contract"]
    )
    try:
        contract = load_contract(contract_path)
        before = load_snapshot(before_path)
        after = load_snapshot(after_path)
        result = verify_snapshots(before, after, contract)
    except Exception as exc:  # reading/validation failures are data, not a traceback to the client
        payload = {
            "schema": "gbyz.error.v0",
            "ok": False,
            "exit_code": EXIT_CODES["ERROR"],
            "error": {"kind": _error_kind(exc), "message": str(exc)},
        }
        return _tool_result(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2), is_error=True
        )

    argv = [
        "gbyz", "verify",
        "--before", before_path,
        "--after", after_path,
        "--contract", contract_path,
        "--format", fmt,
    ]
    evidence = dict(result)
    evidence["provenance"] = build_provenance(
        {"before": before_path, "after": after_path, "contract": contract_path},
        argv,
        version=__version__,
    )
    if fmt == "json":
        text = json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    elif fmt == "md":
        text = render_markdown(evidence, evidence["provenance"])
    else:
        text = render_text(evidence) + "\n"
    # FAIL / UNVERIFIED are valid tool results with structured evidence, not protocol errors.
    return _tool_result(text, False)


class McpError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _dispatch(method: str, params: Any) -> Any:
    if method == "initialize":
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        version = requested if requested == PROTOCOL_VERSION else PROTOCOL_VERSION
        return {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "gbyz-verify", "version": __version__},
            "instructions": (
                "Read-only change-contract verification for EasyEDA/JLCEDA netlist snapshots. "
                "Use gbyz_verify. PASS=0, FAIL=1, UNVERIFIED=2, ERROR=3. "
                "A tool receipt is not evidence; read the returned structured fields."
            ),
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if not isinstance(params, dict):
            raise McpError(-32602, "tools/call params must be an object")
        name = params.get("name")
        if name != TOOL_NAME:
            raise McpError(-32602, f"unknown tool: {name!r}")
        return call_verify(params.get("arguments", {}))
    raise McpError(-32601, f"method not found: {method}")


def handle_message(message: Any) -> dict[str, Any] | None:
    """Return one JSON-RPC response for a request; None for a notification."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or "method" not in message:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
    has_id = "id" in message
    mid = message.get("id")
    try:
        result = _dispatch(message["method"], message.get("params"))
    except McpError as exc:
        if not has_id:
            return None
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": exc.code, "message": exc.message}}
    except Exception as exc:  # never let a malformed request kill the stdio loop
        if not has_id:
            return None
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(exc)}}
    if not has_id:
        return None  # notifications/initialized, notifications/cancelled, etc.
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(in_stream=None, out_stream=None) -> int:
    """Serve newline-delimited JSON-RPC (MCP stdio transport)."""
    src = in_stream or sys.stdin
    dst = out_stream or sys.stdout
    for stream in (src, dst):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    for raw in src:
        if not raw.strip():
            continue
        try:
            message = json.loads(raw)
        except json.JSONDecodeError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            response = handle_message(message)
        if response is not None:
            dst.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
            dst.flush()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="gbyz-mcp", description="改必有证只读 stdio MCP server")
    parser.add_argument("--version", action="version", version=__version__)
    parser.parse_args()
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
