"""Contract examples only: no retrieval, embeddings, personal data, or API calls."""

import copy
import json
import unittest

from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from referencing import Registry, Resource
from paper_agent.paths import project_root


ROOT = project_root() / "schemas"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class RetrievalContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = read("retrieval-result.schema.json")
        response = read("retrieval-response.schema.json")
        for schema in (result, response):
            Draft202012Validator.check_schema(schema)
        registry = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in (result, response)])
        cls.validator = Draft202012Validator(response, registry=registry, format_checker=FormatChecker())

    def setUp(self):
        self.example = read("examples/retrieval-response.json")

    def test_direct_and_related_results_and_partial_empty_response(self):
        self.validator.validate(self.example)
        self.validator.validate(read("examples/retrieval-partial-response.json"))

    def test_required_fields_and_unknown_fields_are_rejected(self):
        for key in ("origin", "attribution", "verification", "retrieval"):
            value = copy.deepcopy(self.example)
            del value["results"][0][key]
            with self.assertRaises(ValidationError):
                self.validator.validate(value)
        for key in ("confidence", "stance"):
            value = copy.deepcopy(self.example)
            value["results"][0][key] = "supported"
            with self.assertRaises(ValidationError):
                self.validator.validate(value)

    def test_paper_fragment_requires_own_paper_location_not_a_notes_citation(self):
        item = self.example["results"][0]
        item["origin"]["record"]["object_type"] = "paper_content"
        with self.assertRaises(ValidationError):
            self.validator.validate(self.example)
        item["origin"] = item["source_refs"][0]["origin"]
        self.validator.validate(self.example)
        item["origin"]["record"]["object_type"] = "knowledge_note"
        with self.assertRaises(ValidationError):
            self.validator.validate(self.example)

    def test_related_result_requires_learning_note_path_and_no_invented_direct_method(self):
        mutations = (
            lambda r: r.update(expansion_paths=[]),
            lambda r: r.update(methods=["semantic"]),
            lambda r: r["expansion_paths"][0]["records"][1].update(object_type="paper"),
            lambda r: r["expansion_paths"][0]["records"].append(
                {"object_type": "paper", "record_id": "extra", "version": None}
            ),
        )
        for mutation in mutations:
            value = copy.deepcopy(self.example)
            mutation(value["results"][1]["retrieval"])
            with self.assertRaises(ValidationError):
                self.validator.validate(value)

    def test_failed_step_and_truncation_require_explanation(self):
        value = copy.deepcopy(self.example)
        value["steps"][0]["status"] = "failed"
        with self.assertRaises(ValidationError):
            self.validator.validate(value)
        value = copy.deepcopy(self.example)
        value["truncation"]["truncated"] = True
        with self.assertRaises(ValidationError):
            self.validator.validate(value)

    def test_review_claim_requires_evidence_and_does_not_follow_learning_pass(self):
        item = self.example["results"][0]
        item["verification"]["learning_assessments"] = [
            {
                "goal": "合成学习目标",
                "assessment": "passed",
                "assessment_record": {"object_type": "qa_record", "record_id": "verify_example", "version": None},
            }
        ]
        self.validator.validate(self.example)
        self.assertEqual("unverified", item["verification"]["content_status"])
        item["verification"]["content_status"] = "reviewed"
        with self.assertRaises(ValidationError):
            self.validator.validate(self.example)

    def test_page_pointer_and_score_constraints(self):
        for change in ("page", "pointer", "score"):
            value = copy.deepcopy(self.example)
            if change == "page":
                value["results"][0]["source_refs"][0]["origin"]["paper_location"]["pdf_page"] = 0
            elif change == "pointer":
                value["results"][0]["origin"]["content_pointer"] = "not-a-json-pointer"
            else:
                value["results"][0]["retrieval"]["scores"] = [{"method": "semantic", "value": 0.9}]
            with self.assertRaises(ValidationError):
                self.validator.validate(value)
