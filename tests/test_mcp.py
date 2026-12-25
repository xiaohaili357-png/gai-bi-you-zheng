"""Protocol-level tests for the read-only gbyz stdio MCP server."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gbyz.mcp_server import TOOL_NAME, handle_message  # noqa: E402

W1 = ROOT / "gate0" / "w1_probes"
BEFORE = W1 / "v1-before.snapshot.json"
AC02_AFTER = W1 / "w1-merge2-reopen.snapshot.json"
CONTRACT = ROOT / "examples" / "contracts" / "gate0-ac01.json"


class McpProtocolTests(unittest.TestCase):
    def test_initialize_and_tools_list(self):
        init = handle_message({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "unit", "version": "0"}},
        })
        self.assertEqual(init["result"]["protocolVersion"], "2024-11-05")
        self.assertIn("tools", init["result"]["capabilities"])

        listed = handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = listed["result"]["tools"]
        self.assertEqual(tools[0]["name"], TOOL_NAME)
        self.assertTrue(tools[0]["annotations"]["readOnlyHint"])
        self.assertFalse(tools[0]["annotations"]["destructiveHint"])
        self.assertEqual(tools[0]["inputSchema"]["required"], ["before", "after", "contract"])

    def test_notification_has_no_response(self):
        self.assertIsNone(handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_unknown_method_returns_jsonrpc_error(self):
        reply = handle_message({"jsonrpc": "2.0", "id": 3, "method": "bogus"})
        self.assertEqual(reply["error"]["code"], -32601)

    def test_pass_is_valid_tool_result_not_protocol_error(self):
        reply = handle_message({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": TOOL_NAME, "arguments": {
                "before": str(BEFORE), "after": str(AC02_AFTER),
                "contract": str(CONTRACT), "output_format": "json",
            }},
        })
        result = reply["result"]
        self.assertFalse(result["isError"])
        payload = json.loads(result["content"][0]["text"])
        # This pair is the real wrong-wire negative: FAIL is a valid answer.
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertEqual(payload["exit_code"], 1)
        self.assertEqual(payload["summary"]["violations"], 5)
        self.assertEqual(payload["diagnosis"]["schema"], "gbyz.diagnosis.v0")
        self.assertIn("reproduce", payload["provenance"])

    def test_pass_positive_returns_exit_zero(self):
        reply = handle_message({
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": TOOL_NAME, "arguments": {
                "before": str(ROOT / "gate0" / "probes" / "netlist-v1-before.json"),
                "after": str(ROOT / "gate0" / "probes" / "netlist-v1-after.json"),
                "contract": str(CONTRACT), "output_format": "md",
            }},
        })
        self.assertFalse(reply["result"]["isError"])
        text = reply["result"]["content"][0]["text"]
        self.assertIn("**判定：PASS**", text)
        self.assertIn("下一步核对", text)

    def test_missing_contract_is_structured_error_result(self):
        reply = handle_message({
            "jsonrpc": "2.0", "id": 6, "method": "tools/call",
            "params": {"name": TOOL_NAME, "arguments": {
                "before": str(BEFORE), "after": str(AC02_AFTER),
                "contract": str(ROOT / "no-such-contract.json"),
                "output_format": "json",
            }},
        })
        result = reply["result"]
        self.assertTrue(result["isError"])
        error = json.loads(result["content"][0]["text"])
        self.assertEqual(error["schema"], "gbyz.error.v0")
        self.assertEqual(error["exit_code"], 3)
        self.assertEqual(error["error"]["kind"], "contract")

    def test_unknown_tool_name_is_invalid_params(self):
        reply = handle_message({
            "jsonrpc": "2.0", "id": 7, "method": "tools/call",
            "params": {"name": "not_a_tool", "arguments": {}},
        })
        self.assertEqual(reply["error"]["code"], -32602)

    def test_stdio_roundtrip_uses_newline_delimited_jsonrpc(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "stdio-test", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": TOOL_NAME, "arguments": {
                 "before": str(BEFORE), "after": str(AC02_AFTER),
                 "contract": str(CONTRACT), "output_format": "json"}}},
        ]
        body = "\n".join(json.dumps(x, ensure_ascii=False) for x in messages) + "\n"
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
        proc = subprocess.run(
            [sys.executable, "-m", "gbyz.mcp_server"],
            input=body, capture_output=True, text=True, encoding="utf-8", env=env, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual([x["id"] for x in lines], [1, 2, 3])  # no reply for notification
        self.assertEqual(lines[1]["result"]["tools"][0]["name"], TOOL_NAME)
        payload = json.loads(lines[2]["result"]["content"][0]["text"])
        self.assertEqual((payload["verdict"], payload["exit_code"]), ("FAIL", 1))


if __name__ == "__main__":
    unittest.main()
