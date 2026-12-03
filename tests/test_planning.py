from fixture_data import DATA
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from paper_agent.agent.planning import Planner, PlanningError


def response(name, args):
    return {
        "status": "completed",
        "output": [
            {"type": "reasoning", "id": "reasoning-test", "encrypted_content": "opaque", "summary": []},
            {"type": "function_call", "name": name, "arguments": json.dumps(args), "call_id": "call-test"},
        ],
    }


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        self.paper = json.loads(next((DATA / "results/4papers").glob("*.json")).read_text(encoding="utf-8"))

    def plan(self):
        return {
            "part": "planning",
            "goal": "理解动作生成",
            "materials": [{"paper_id": self.paper["id"], "paper_content_id": self.paper["active_run_id"]}],
            "plan": [
                {"behavior": "reading", "description": "阅读方法，理解动作输入输出。"},
                {"behavior": "verification", "description": "结束前验证理解。"},
            ],
        }

    def test_read_then_submit_keeps_instructions_and_saves_only_plan(self):
        replies = iter([response("read_paper_pages", {"start": 2, "end": 2}), response("submit_plan", self.plan())])
        requests = []

        def model(history, instructions, **kwargs):
            requests.append((json.loads(json.dumps(history)), instructions, kwargs))
            return next(replies)

        result = Planner(data=DATA, generator=model, output_root=self.output).start(self.paper["id"], "理解动作生成")
        self.assertEqual("planned", result["status"])
        self.assertEqual(self.plan(), json.loads(Path(result["plan_path"]).read_text(encoding="utf-8")))
        self.assertEqual(requests[0][1], requests[1][1])
        self.assertIn("论文材料准备", requests[0][1])
        self.assertTrue(any(x.get("type") == "reasoning" for x in requests[1][0]))
        self.assertTrue(any(x.get("type") == "function_call_output" for x in requests[1][0]))

    def test_clarification_pauses_and_resumes_with_real_reply(self):
        planner = Planner(
            data=DATA,
            generator=lambda *a, **kw: response("ask_user", {"question": "需要公式推导吗？"}),
            output_root=self.output,
        )
        result = planner.start(self.paper["id"], "理解动作生成")
        self.assertEqual("awaiting_user", result["status"])
        self.assertFalse((self.output / "results").exists())

        def model(history, *a, **kw):
            self.assertEqual({"user_reply": "先理解直觉"}, json.loads(history[-1]["output"]))
            return response("submit_plan", self.plan())

        resumed = Planner(data=DATA, generator=model, output_root=self.output).resume(result["run_id"], "先理解直觉")
        self.assertEqual("planned", resumed["status"])
        with self.assertRaises(PlanningError):
            planner.resume(result["run_id"], "再次回答")

    def test_bad_references_and_disabled_behavior_never_saved(self):
        for bad in ("reference", "behavior"):
            plan = self.plan()
            if bad == "reference":
                plan["materials"][0]["paper_content_id"] = "fake"
            else:
                plan["plan"][0]["behavior"] = "profile-change"
            with patch("paper_agent.agent.planning.MAX_CALLS", 2):
                result = Planner(
                    data=DATA,
                    generator=lambda *a, plan=plan, **kw: response("submit_plan", plan),
                    output_root=self.output,
                ).start(self.paper["id"], "目标")
            self.assertEqual("budget_exhausted", result["status"])
            self.assertFalse((self.output / "results").exists())

    def test_rejected_tool_call_returns_specific_reason_then_model_can_fix(self):
        missing_verification = self.plan()
        missing_verification["plan"] = missing_verification["plan"][:1]
        bad_reference = self.plan()
        bad_reference["materials"][0]["paper_content_id"] = "fake"
        replies = iter(
            [
                response("submit_plan", missing_verification),
                response("submit_plan", bad_reference),
                response("read_paper_pages", {"start": 1, "end": 9}),
                response("submit_plan", self.plan()),
            ]
        )
        errors = []

        def model(history, *a, **kw):
            if history[-1].get("type") == "function_call_output":
                errors.append(json.loads(history[-1]["output"]))
            return next(replies)

        result = Planner(data=DATA, generator=model, output_root=self.output).start(self.paper["id"], "理解动作生成")
        self.assertEqual("planned", result["status"])
        self.assertEqual(["tool_call_rejected"] * 3, [e["error"] for e in errors])
        self.assertIn("verification", errors[0]["message"])
        self.assertIn("paper and parse-version", errors[1]["message"])
        self.assertEqual("read_paper_pages", errors[2]["tool"])
        self.assertIn("one to three pages", errors[2]["message"])

    def test_page_read_sends_each_text_once_without_local_paths(self):
        outputs = []

        def model(history, *a, **kw):
            if history[-1].get("type") == "function_call_output":
                outputs.append(json.loads(history[-1]["output"]))
                return response("submit_plan", self.plan())
            return response("read_paper_pages", {"start": 2, "end": 3})

        Planner(data=DATA, generator=model, output_root=self.output).start(self.paper["id"], "理解动作生成")
        view = outputs[0]
        self.assertEqual({"paper_id", "paper_content_id", "pages"}, set(view))
        self.assertEqual(self.paper["active_run_id"], view["paper_content_id"])
        self.assertEqual([2, 3], [p["pdf_page"] for p in view["pages"]])
        self.assertTrue(all("text" in p and "blocks" not in p for p in view["pages"]))  # pdfplumber: no blocks
        self.assertNotIn(DATA.as_posix().split("/")[-2], json.dumps(view))  # no local pdf_path

    def test_page_view_prefers_blocks_over_duplicate_page_text(self):
        from paper_agent.agent.planning import page_view

        content = {
            "paper_id": "p",
            "parse_run_id": "r",
            "pdf_path": "C:/secret/a.pdf",
            "limitations": ["x"],
            "parse": {"backend": "docling"},
            "pages": [
                {"pdf_page": 1, "text": "Title\n\nBody", "warning": None},
                {"pdf_page": 2, "text": "", "warning": "No text extracted"},
            ],
            "blocks": [
                {"id": "r:block:0", "pdf_page": 1, "type": "section_header", "text": "Title", "bbox": [0, 0, 1, 1]},
                {"id": "r:block:1", "pdf_page": 1, "type": "text", "text": "Body", "warning": "formula"},
            ],
        }
        view = page_view(content)
        self.assertEqual(
            {
                "paper_id": "p",
                "paper_content_id": "r",
                "pages": [
                    {
                        "pdf_page": 1,
                        "blocks": [
                            {"block_id": "r:block:0", "type": "section_header", "text": "Title"},
                            {"block_id": "r:block:1", "type": "text", "text": "Body", "warning": "formula"},
                        ],
                    },
                    {"pdf_page": 2, "text": "", "warning": "No text extracted"},
                ],
            },
            view,
        )

    def test_schema_error_names_field_and_file_errors_hide_paths(self):
        from jsonschema import ValidationError as VE
        from paper_agent.agent.planning import tool_error

        try:
            from jsonschema import Draft202012Validator

            Draft202012Validator({"type": "object", "properties": {"start": {"type": "integer"}}}).validate(
                {"start": "x"}
            )
        except VE as exc:
            detail = tool_error("read_paper_pages", exc)
        self.assertEqual(("schema_validation", ["start"]), (detail["kind"], detail["field"]))
        hidden = tool_error("read_learning_record", FileNotFoundError(2, "missing", r"C:\Users\someone\secret.json"))
        self.assertNotIn("someone", json.dumps(hidden))

    def test_incomplete_and_error_do_not_retry_or_save(self):
        result = Planner(data=DATA, generator=lambda *a, **kw: {"status": "incomplete"}, output_root=self.output).start(
            self.paper["id"], "目标"
        )
        self.assertEqual("incomplete", result["status"])

        def failing(*a, **kw):
            raise RuntimeError("not a user-facing exception")

        with self.assertRaises(PlanningError):
            Planner(data=DATA, generator=failing, output_root=self.output).start(self.paper["id"], "目标")
        self.assertFalse((self.output / "results").exists())
