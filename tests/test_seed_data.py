"""Offline data-model validation; no AWS credentials required."""
import importlib.util
import json
from pathlib import Path
import unittest
from copy import deepcopy


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("seed", ROOT / "backend" / "seed.py")
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)
original = json.loads((ROOT / "patch" / "public" / "data" / "portfolio.json").read_text(encoding="utf-8"))


class SeedValidation(unittest.TestCase):
    def test_project_schema_and_counts(self):
        counts = seed.validate_data(original)
        self.assertEqual(counts["projects"], 3)
        self.assertEqual(counts["skills"], 8)
        self.assertEqual(counts["steps"], 8)
        self.assertGreater(counts["project_skill_edges"], 0)

    def test_no_unknown_skill(self):
        data = deepcopy(original)
        data["projects"][0]["skills"].append("not-a-skill")
        with self.assertRaises(ValueError):
            seed.validate_data(data)

    def test_no_duplicate_step_number(self):
        data = deepcopy(original)
        data["pipeline"]["dot-pacman"][1]["step_no"] = 1
        with self.assertRaises(ValueError):
            seed.validate_data(data)

    def test_no_path_escape(self):
        data = deepcopy(original)
        data["pipeline"]["dot-pacman"][1]["media_key"] = "../secret.txt"
        with self.assertRaises(ValueError):
            seed.validate_data(data)

    def test_no_duplicate_project(self):
        data = deepcopy(original)
        data["projects"][1]["project_id"] = data["projects"][0]["project_id"]
        with self.assertRaises(ValueError):
            seed.validate_data(data)


if __name__ == "__main__":
    unittest.main()
