"""R551 pre-freeze: what eth.drpc.org answers to a reverting eth_call, and what R549's eth_call makes of it.

The runner's `strict` stops the run on a non-200 answer; this shows a revert is a 200 with an error body, so it
passes `strict` and reads as None (unread), as in R549. The call is USDC's proxy with an unknown selector (0xdeadbeef).
usage (repo root): python experiments/pendle_pt_fix_v1/prefreeze/revert_check.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_pendle_pt as rp  # noqa: E402

USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                      "params": [{"to": USDC, "data": "0xdeadbeef"}, "latest"]}).encode()
status, body = rp.get_json(rp.RPC, data=payload)
print("request:", payload.decode())
print("http status:", status)
print("body:", json.dumps(body)[:400])
print("R549 eth_call reads:", rp.eth_call(USDC, "0xdeadbeef", "latest"))
