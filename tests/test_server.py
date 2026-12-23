"""Starts the real server over stdio and calls all four tools, as an MCP app would."""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_tools_over_stdio():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "scheme_assistant.server"])
        async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
            await s.initialize()

            async def call(tool, **args):
                res = await s.call_tool(tool, args)
                return res, json.loads(res.content[0].text) if res.content[0].text.startswith("{") else None

            names = {t.name for t in (await s.list_tools()).tools}
            assert names == {"search_schemes", "get_scheme_details", "check_eligibility", "list_missing_details"}

            _, found = await call("search_schemes", question="முதியோர் உதவித்தொகைக்கு எப்படி விண்ணப்பிப்பது?")
            assert found["status"] == "answer" and found["schemes"][0]["id"] == 16
            assert all(p["source_url"].startswith("https://") and p["date_checked"] for p in found["passages"])

            _, state = await call("search_schemes", question="How much is the old age pension in Kerala?")
            assert state["status"] == "not_covered" and "passages" not in state
            _, number = await call("search_schemes", question="My number is 1234 5678 9012")
            assert number["status"] == "declined"

            _, held = await call("search_schemes", question="மகளிர் உரிமைத் தொகை பெற யார் தகுதி?")
            assert held["status"] == "rules_not_confirmed"

            _, details = await call("get_scheme_details", scheme_id=26)
            assert "18,000" in details["benefit_en"] and len(details["sources"]) == 2

            _, checked = await call("check_eligibility", profile={"age": 72}, scheme_ids=[12, 14])
            assert [x["verdict"] for x in checked["results"]] == ["eligible", "not eligible"]

            _, ask = await call("list_missing_details", profile={"age": 63}, scheme_ids=[16])
            assert {q["field"] for q in ask["questions"]} == {"destitute", "below_poverty_line"}

            bad, _ = await call("check_eligibility", profile={"aadhaar": "1"})
            assert bad.is_error

    asyncio.run(run())
