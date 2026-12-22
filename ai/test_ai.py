"""Prova CompatChat contro un finto server compatibile OpenAI (niente rete, niente chiavi vere)."""
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai  # noqa: E402

SEEN = []


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": [{"id": "text-embedding-3"}, {"id": "gpt-4o"}, {"id": "gpt-5-mini"}, {"id": "whisper-1"}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append((self.headers.get("Authorization"), req))
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        first = not any(m["role"] == "tool" for m in req["messages"])
        chunks = ([{"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "volume", "arguments": '{"perc'}}]},
                   {"tool_calls": [{"index": 0, "function": {"arguments": 'ento": 30}'}}]}]
                  if first else [{"content": "Fatto, "}, {"content": "volume al 30%."}])
        for d in chunks:
            self.wfile.write(("data: " + json.dumps({"choices": [{"delta": d}]}) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


class Compat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/v1" % cls.srv.server_port
        ai.provider_base = lambda pid: base
        ai.provider_key = lambda pid: "chiave-finta"
        ai.load_conf = lambda: {}
        cls.calls = []
        ai.TOOLS = [(n, d, s, (lambda percento: cls.calls.append(percento) or "ok") if n == "volume" else f) for n, d, s, f in ai.TOOLS]

    def test_strumento_e_risposta(self):
        self.calls.clear()
        out, tools = [], []
        ans = ai.CompatChat("openai").send("alza il volume", on_text=out.append, on_tool=lambda n, ok, o: tools.append((n, ok)))
        self.assertEqual(self.calls, [30])
        self.assertEqual(tools, [("Volume  ·  30%", True)])
        self.assertEqual(ans, "Fatto, volume al 30%.")
        auth, req = SEEN[-1]
        self.assertEqual(auth, "Bearer chiave-finta")
        self.assertEqual(req["messages"][-1], {"role": "tool", "tool_call_id": "c1", "content": "ok"})
        self.assertEqual(req["messages"][0]["role"], "system")

    def test_modelli_filtrati_e_ordinati(self):
        self.assertEqual(ai.list_models("openai"), ["gpt-5-mini", "gpt-4o"])

    def test_gemini_senza_additional_properties(self):
        ai.CompatChat("gemini").send("alza il volume")
        self.assertNotIn("additionalProperties", json.dumps(SEEN[-2][1]["tools"]))


if __name__ == "__main__":
    unittest.main()
