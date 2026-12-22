import io
import json
import os
import subprocess
import sys
import types
import unittest
from unittest import mock

import server
from server import handle, read_message


class CostPerRequestValidationTests(unittest.TestCase):
    def _call(self, **arguments):
        return handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "cost_per_request", "arguments": arguments},
            }
        )

    def test_rejects_negative_rate(self):
        response = self._call(mode="flat", rate=-5995, months=12, requests=30)

        self.assertTrue(response["result"]["isError"])
        self.assertIn("rate must not be negative", response["result"]["content"][0]["text"])

    def test_rejects_zero_months(self):
        response = self._call(mode="flat", rate=5995, months=0, requests=30)

        self.assertTrue(response["result"]["isError"])
        self.assertIn("months must be at least 1", response["result"]["content"][0]["text"])

    def test_rejects_zero_requests(self):
        response = self._call(mode="flat", rate=5995, months=12, requests=0)

        self.assertTrue(response["result"]["isError"])
        self.assertIn("requests must be at least 1", response["result"]["content"][0]["text"])


class ParseErrorStdioTests(unittest.TestCase):
    def _run(self, data):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "server.py")
        return subprocess.run(
            [sys.executable, script],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def _lines(self, proc):
        return [json.loads(line) for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]

    def test_bad_line_answers_parse_error_then_keeps_reading(self):
        data = b'{"oops\n{"jsonrpc":"2.0","id":"p1","method":"ping"}\n'
        proc = self._run(data)

        self.assertEqual(proc.returncode, 0)
        self.assertEqual(self._lines(proc), [
            {"jsonrpc": "2.0", "id": None,
             "error": {"code": -32700, "message": "Parse error"}},
            {"jsonrpc": "2.0", "id": "p1", "result": {}},
        ])

    def test_blank_and_content_length_lines_are_not_parse_errors(self):
        data = b'\r\nContent-Length: 5\r\n\r\n{"jsonrpc":"2.0","id":"p2","method":"ping"}\n'
        proc = self._run(data)

        self.assertEqual(proc.returncode, 0)
        self.assertEqual(self._lines(proc), [
            {"jsonrpc": "2.0", "id": "p2", "result": {}},
        ])

    def test_repro_shape_keeps_server_alive(self):
        data = (b'Content-Length: 5\r\n\r\n{oops\n'
                b'{"jsonrpc":"2.0","id":"p3","method":"ping"}\n')
        proc = self._run(data)

        self.assertEqual(proc.returncode, 0)
        self.assertEqual(self._lines(proc), [
            {"jsonrpc": "2.0", "id": None,
             "error": {"code": -32700, "message": "Parse error"}},
            {"jsonrpc": "2.0", "id": "p3", "result": {}},
        ])

    def test_read_message_raises_parse_error_on_bad_json(self):
        parse_error = getattr(server, "ParseError", None)
        self.assertIsNotNone(parse_error, "server.ParseError must exist")
        fake = types.SimpleNamespace(buffer=io.BytesIO(b'{oops\n'))
        with mock.patch.object(sys, "stdin", fake):
            with self.assertRaises(parse_error):
                read_message()


if __name__ == "__main__":
    unittest.main()
