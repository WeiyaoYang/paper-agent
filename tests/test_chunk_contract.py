"""Chunk contract tests only; no production chunking or index generation."""

import copy
import hashlib
import json
import unittest

from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from referencing import Registry, Resource
from paper_agent.paths import project_root


ROOT = project_root() / "schemas"


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class ChunkContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schemas = [read(name + ".schema.json") for name in ("retrieval-result", "retrieval-chunk")]
        for schema in schemas:
            Draft202012Validator.check_schema(schema)
        registry = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in schemas])
        cls.validator = Draft202012Validator(schemas[1], registry=registry, format_checker=FormatChecker())

    def setUp(self):
        self.example = read("examples/retrieval-chunk.json")

    def test_synthetic_example_matches_source_span_hash_and_documented_id(self):
        self.validator.validate(self.example)
        source_text = "合成示例：图像与语言是输入，连续动作是输出。"
        source_bytes = json.dumps(
            {"content": {"content": source_text}}, ensure_ascii=False, separators=(",", ":")
        ).encode()
        self.assertEqual(hashlib.sha256(source_bytes).hexdigest(), self.example["source_hash"])
        span = self.example["span"]
        self.assertEqual(source_text[span["start"] : span["end"]], self.example["text"])
        material = {
            "record": self.example["origin"]["record"],
            "source_hash": self.example["source_hash"],
            "policy_version": self.example["policy_version"],
            "content_pointer": self.example["origin"]["content_pointer"],
            "start": span["start"],
            "end": span["end"],
        }
        digest = hashlib.sha256(
            json.dumps(material, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual("fragment_" + digest, self.example["fragment_id"])

    def test_missing_identity_provenance_and_limits_are_rejected(self):
        for name in (
            "fragment_id",
            "source_hash",
            "policy_version",
            "origin",
            "span",
            "attribution",
            "verification",
            "limitations",
        ):
            value = copy.deepcopy(self.example)
            del value[name]
            with self.assertRaises(ValidationError):
                self.validator.validate(value)

    def test_invalid_id_hash_offsets_and_empty_text_are_rejected(self):
        for key, invalid in (("fragment_id", "fragment_random"), ("source_hash", "not-a-hash"), ("text", "")):
            value = copy.deepcopy(self.example)
            value[key] = invalid
            with self.assertRaises(ValidationError):
                self.validator.validate(value)
        for key, invalid in (("start", -1), ("end", 0)):
            value = copy.deepcopy(self.example)
            value["span"][key] = invalid
            with self.assertRaises(ValidationError):
                self.validator.validate(value)

    def test_first_version_does_not_accept_summaries_or_retrieval_scores(self):
        value = copy.deepcopy(self.example)
        value["text_kind"] = "derived_summary"
        with self.assertRaises(ValidationError):
            self.validator.validate(value)
        value = copy.deepcopy(self.example)
        value["similarity"] = 0.9
        with self.assertRaises(ValidationError):
            self.validator.validate(value)

    def test_paper_content_requires_page_and_non_paper_cannot_borrow_a_citation_location(self):
        value = copy.deepcopy(self.example)
        value["origin"]["record"]["object_type"] = "paper_content"
        with self.assertRaises(ValidationError):
            self.validator.validate(value)
        value["origin"]["paper_location"] = {
            "paper_id": "paper_example",
            "paper_content_id": "parse_example",
            "pdf_page": 1,
            "block_id": None,
        }
        self.validator.validate(value)
        value["origin"]["record"]["object_type"] = "knowledge_note"
        with self.assertRaises(ValidationError):
            self.validator.validate(value)

    def test_unknown_context_relations_are_rejected(self):
        self.example["context"]["references"] = [{"relation": "proves", "origin": self.example["origin"]}]
        with self.assertRaises(ValidationError):
            self.validator.validate(self.example)

    def test_schema_does_not_claim_to_check_source_truth(self):
        # Explicitly document the boundary: later extraction code must reject mismatched text.
        self.example["text"] = "结构符合，但并不来自上面的原文切片。"
        self.validator.validate(self.example)
