import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FoundationTest(unittest.TestCase):
    def test_pillars_rungs_and_experiments(self):
        spec = json.loads((ROOT / "spec/registry-v1.json").read_text(encoding="utf-8"))
        self.assertEqual([p["id"] for p in spec["pillars"]], [f"phi{i:02}" for i in range(1, 10)])
        self.assertEqual([r["id"] for r in spec["rungs"]], [f"R{i:02}" for i in range(11)])
        self.assertEqual(spec["experiments"], list("ABCDEFG"))

    def test_bounded_schema_rejects_physical_controls_by_shape(self):
        spec = json.loads((ROOT / "schemas/simulation-v1.schema.json").read_text())
        self.assertFalse(spec["additionalProperties"])
        self.assertEqual(set(spec["required"]), {"station", "steps", "seed", "scale"})
        self.assertEqual(spec["properties"]["steps"]["maximum"], 256)
        self.assertEqual(len(spec["properties"]["station"]["enum"]), 8)

    def test_public_boundaries_are_explicit(self):
        charter = (ROOT / "docs/constitution.md").read_text(encoding="utf-8")
        self.assertIn("No authority for physical intervention", charter)
        self.assertIn("proof confer no operational permission", charter)
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))
