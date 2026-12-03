"""Offline tests for the Week 13 read API."""
import importlib.util
import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock
import unittest


def get_module():
    spec = importlib.util.spec_from_file_location("handler", Path(__file__).resolve().parents[1] / "backend" / "handler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ReadApiTest(unittest.TestCase):
    def setUp(self):
        self.m = get_module()
        self.m.table = lambda key: MagicMock()

    def test_reject_post(self):
        resp = self.m.lambda_handler({"requestContext": {"http": {"method": "POST"}}, "rawPath": "/graph"}, None)
        self.assertEqual(resp["statusCode"], 405)

    def test_unknown_route(self):
        resp = self.m.lambda_handler({"requestContext": {"http": {"method": "GET"}}, "rawPath": "/missing"}, None)
        self.assertEqual(resp["statusCode"], 404)

    def test_decimal_encoding(self):
        self.assertEqual(self.m.encode_decimal(Decimal("2")), 2)
        self.assertEqual(self.m.encode_decimal(Decimal("2.5")), 2.5)

    def test_long_skill_id(self):
        resp = self.m.lambda_handler({"requestContext": {"http": {"method": "GET"}}, "rawPath": "/graph",
                                     "queryStringParameters": {"skill_id": "x" * 81}}, None)
        self.assertEqual(resp["statusCode"], 400)

    def test_projects_response(self):
        self.m.scan_items = lambda tab: [
            {"project_id": "dot-pacman", "period": "2026.09"},
            {"project_id": "safelift-xr", "period": "2026.07"}
        ]
        result = self.m.lambda_handler(
            {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/projects"}, None)
        self.assertEqual(result["statusCode"], 200)
        data = json.loads(result["body"])
        self.assertEqual(data["projects"][0]["project_id"], "dot-pacman")

    def test_project_detail_not_found(self):
        self.m.table = lambda env: MagicMock(get_item=MagicMock(return_value={}))
        result = self.m.lambda_handler(
            {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/projects/missing"}, None)
        self.assertEqual(result["statusCode"], 404)

    def test_pipeline_order(self):
        self.m.query_items = lambda tab, **kwargs: [
            {"project_id": "dot-pacman", "step_no": 1, "title": "input"},
            {"project_id": "dot-pacman", "step_no": 2, "title": "detection"}
        ]
        result = self.m.lambda_handler(
            {"requestContext": {"http": {"method": "GET"}},
             "rawPath": "/projects/dot-pacman/pipeline"}, None)
        self.assertEqual(result["statusCode"], 200)
        data = json.loads(result["body"])
        self.assertEqual([x["step_no"] for x in data["steps"]], [1, 2])

    def test_graph_skill_index_is_queried(self):
        called = {}
        def fake_query(table, **kwargs):
            called.update(kwargs)
            return [{"project_id": "dot-pacman", "skill_id": "hci"}]
        self.m.query_items = fake_query
        self.m.scan_items = lambda tab: [{"skill_id": "hci", "name": "HCI"}]
        result = self.m.lambda_handler(
            {"requestContext": {"http": {"method": "GET"}},
             "rawPath": "/graph", "queryStringParameters": {"skill_id": "hci"}}, None)
        self.assertEqual(result["statusCode"], 200)
        self.assertEqual(called["IndexName"], "skill_id-index")
        self.assertEqual(json.loads(result["body"])["edges"][0]["skill_id"], "hci")


if __name__ == "__main__":
    unittest.main()
