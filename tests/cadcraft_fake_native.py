"""Explicit synthetic stdio peer for ordinary tests; never vendor qualification."""

import json
import sys

assert sys.argv[1:] == ["mcp"]
count = 0
schemas = {
    "inspect_drawing": {"entities": {"type": "boolean"}, "limit": {"type": "integer"}},
    "query_entities": {"limit": {"type": "integer"}, "offset": {"type": "integer"}},
    "execute": {"command": {"type": "string"}, "params": {"type": "object"}},
    "script": {"text": {"type": "string"}},
}
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    method, params = request["method"], request.get("params", {})
    if method == "initialize":
        result = {
            "protocolVersion": "2025-06-18",
            "serverInfo": {"name": "cadcraft", "version": "0.12.0"},
            "capabilities": {"tools": {}},
        }
    elif method == "tools/list":
        result = {
            "tools": [
                {"name": name, "inputSchema": {"type": "object", "properties": fields}}
                for name, fields in schemas.items()
            ]
        }
    elif method == "tools/call":
        count += 1
        result = {
            "isError": False,
            "content": [{"type": "text", "text": json.dumps({"fixture": True, "calls": count, "entities": []})}],
        }
    else:
        result = {}
    print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
