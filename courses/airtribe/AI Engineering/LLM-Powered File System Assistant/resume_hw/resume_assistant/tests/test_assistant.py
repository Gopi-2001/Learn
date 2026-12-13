"""Tests for the tool-calling loop using a fake LLM client (no network/API key needed)."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fs_tools
import llm_file_assistant as lfa

RESUMES = Path(__file__).resolve().parent.parent / "resumes"


def tool_call(call_id, name, args):
    raw = args if isinstance(args, str) else json.dumps(args)
    return NS(id=call_id, function=NS(name=name, arguments=raw))


def reply(content=None, tool_calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=tool_calls))])


class FakeClient:
    """Returns scripted responses in order and records what it was sent."""

    def __init__(self, scripted):
        self.scripted = list(scripted)
        self.calls = []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(json.loads(json.dumps(kwargs["messages"], default=str)))
        return self.scripted.pop(0)


class TestAssistantLoop(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(RESUMES, self.tmp / "resumes")
        fs_tools.set_root(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_chained_tool_calls_then_final_answer(self):
        client = FakeClient([
            reply(tool_calls=[tool_call("1", "list_files", {"directory": "resumes", "extension": "pdf"})]),
            reply(tool_calls=[tool_call("2", "read_file", {"filepath": "resumes/resume_john_doe.pdf"})]),
            reply(tool_calls=[tool_call("3", "write_file", {"filepath": "summaries/john.md", "content": "Summary"})]),
            reply(content="Done, saved summaries/john.md"),
        ])
        out = lfa.FileAssistant(client=client, verbose=False).ask("Create a summary file")
        self.assertEqual(out, "Done, saved summaries/john.md")
        self.assertTrue((self.tmp / "summaries/john.md").exists())
        # tool result from list_files was fed back to the LLM on the next call
        last_tool_msg = [m for m in client.calls[1] if m["role"] == "tool"][0]
        self.assertIn("resume_john_doe.pdf", last_tool_msg["content"])

    def test_errors_are_fed_back_not_raised(self):
        client = FakeClient([
            reply(tool_calls=[
                tool_call("1", "read_file", {"filepath": "resumes/broken.pdf"}),
                tool_call("2", "no_such_tool", {}),
                tool_call("3", "read_file", "{not json"),
                tool_call("4", "read_file", {"wrong_arg": 1}),
            ]),
            reply(content="Handled"),
        ])
        out = lfa.FileAssistant(client=client, verbose=False).ask("go")
        self.assertEqual(out, "Handled")
        tool_msgs = [m for m in client.calls[1] if m["role"] == "tool"]
        self.assertEqual(len(tool_msgs), 4)
        self.assertTrue(all('"success": false' in m["content"] for m in tool_msgs))

    def test_max_iterations_stops_infinite_loop(self):
        loop = [reply(tool_calls=[tool_call(str(i), "list_files", {"directory": "resumes"})])
                for i in range(lfa.MAX_ITERATIONS + 5)]
        out = lfa.FileAssistant(client=FakeClient(loop), verbose=False).ask("loop")
        self.assertIn("maximum", out)

    def test_large_content_truncated_for_llm(self):
        big = {"success": True, "content": "x" * (lfa.MAX_TOOL_CONTENT_CHARS + 500)}
        payload = json.loads(lfa._prepare_for_llm(big))
        self.assertTrue(payload["truncated"])
        self.assertEqual(len(payload["content"]), lfa.MAX_TOOL_CONTENT_CHARS)

    def test_missing_api_key_message(self):
        import os
        old = os.environ.pop("OPENROUTER_API_KEY", None)
        try:
            with self.assertRaises(RuntimeError):
                lfa.FileAssistant()
        finally:
            if old:
                os.environ["OPENROUTER_API_KEY"] = old


if __name__ == "__main__":
    unittest.main()
