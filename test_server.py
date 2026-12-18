import unittest

from server import handle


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

    def _call_tool(self, tool, arguments):
        return handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool, "arguments": arguments},
            }
        )

    def test_rejects_fractional_counts(self):
        for tool in ("cost_per_request", "compare_lanes"):
            for field in ("months", "requests"):
                with self.subTest(tool=tool, field=field):
                    lane = {"name": "flat sub", "mode": "flat", "rate": 5995,
                            "months": 12, "requests": 30}
                    lane[field] = 1.5
                    arguments = lane if tool == "cost_per_request" else {"lanes": [lane]}
                    response = self._call_tool(tool, arguments)

                    self.assertTrue(response["result"].get("isError", False))
                    self.assertIn(f"{field} must be an integer",
                                  response["result"]["content"][0]["text"])

    def test_accepts_integer_valued_numbers(self):
        response = self._call(mode="flat", rate=5995, months=12.0, requests=30.0)

        self.assertFalse(response["result"].get("isError", False))


if __name__ == "__main__":
    unittest.main()
