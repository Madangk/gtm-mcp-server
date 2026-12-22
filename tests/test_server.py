"""End-to-end: talk to the server through a real MCP client, in-process."""
import unittest

try:
    from mcp.client import Client
    from gtm_mcp.server import server
except ImportError:  # mcp not installed
    Client = None


@unittest.skipIf(Client is None, "mcp package not installed")
class TestServer(unittest.IsolatedAsyncioTestCase):
    async def test_lists_tools_prompts_and_resources(self):
        async with Client(server) as c:
            tools = {t.name for t in (await c.list_tools()).tools}
            self.assertEqual(tools, {"get_open_roles", "score_buying_signals", "meddpicc_scorecard",
                                     "roi_estimate", "commit_recommendation"})
            prompts = {p.name for p in (await c.list_prompts()).prompts}
            self.assertEqual(prompts, {"account_brief", "call_review"})
            res = await c.read_resource("gtm://meddpicc/question-bank")
            self.assertIn("Economic buyer", res.contents[0].text)

    async def test_call_tools(self):
        async with Client(server) as c:
            r = await c.call_tool("score_buying_signals", {"job_titles": ["Head of Data", "Senior Data Engineer"]})
            self.assertFalse(r.is_error)
            self.assertEqual(r.structured_content["result"]["status"], "Warm")
            r = await c.call_tool("meddpicc_scorecard", {"metrics": 2, "champion": 2})
            self.assertEqual(r.structured_content["result"]["total"], 4)

    async def test_invalid_input_is_an_error_not_a_crash(self):
        async with Client(server) as c:
            r = await c.call_tool("meddpicc_scorecard", {"metrics": 7})
            self.assertTrue(r.is_error)


if __name__ == "__main__":
    unittest.main()
