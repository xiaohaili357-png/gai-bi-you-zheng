"""Small reproducible MCP smoke demo (real subprocess, newline-delimited JSON-RPC)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W4 = ROOT / "gate0" / "w4_probes" / "snapshots"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    p = subprocess.Popen(
        [sys.executable, "-m", "gbyz.mcp_server"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", env=env,
    )

    def send(message):
        p.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        p.stdin.flush()
        return json.loads(p.stdout.readline())

    try:
        init = send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                     "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                "clientInfo": {"name": "mcp-smoke", "version": "0"}}})
        print("[MCP] server:", init["result"]["serverInfo"])
        print("[MCP] protocol:", init["result"]["protocolVersion"])
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        p.stdin.flush()

        listed = send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool = listed["result"]["tools"][0]
        print("[MCP] tool:", tool["name"], "readOnlyHint=", tool["annotations"]["readOnlyHint"])

        reply = send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "gbyz_verify", "arguments": {
                          "before": str(W4 / "before.snapshot.json"),
                          "after": str(W4 / "merge2-after.snapshot.json"),
                          "contract": str(ROOT / "examples" / "contracts" / "gate0-ac01.json"),
                          "output_format": "json"}}})
        result = reply["result"]
        payload = json.loads(result["content"][0]["text"])
        print("[MCP] isError:", result["isError"])
        print("[MCP] verdict:", payload["verdict"], "exit_code:", payload["exit_code"])
        print("[MCP] violations:", payload["summary"]["violations"],
              "missing:", payload["summary"]["missing_evidence"])
        print("[MCP] primary:", payload["diagnosis"]["primary"]["path"],
              "| code:", payload["diagnosis"]["primary"]["code"])
    finally:
        p.stdin.close()
        rc = p.wait(timeout=10)
        err = p.stderr.read().strip()
        if err:
            print("[MCP stderr]", err)
    if rc != 0:
        return rc
    print("[MCP OK] FAIL is a valid tool result (isError=false); read-only handshake and call succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
