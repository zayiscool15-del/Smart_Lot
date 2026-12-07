import tempfile
import unittest
from pathlib import Path

from app import MAP_URL, create_app


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "catalog.sqlite3"
        self.client = create_app(self.database).test_client()

    def test_directory(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Find a campus parking lot", response.data)

    def test_search_normalizes_lot_code(self):
        response = self.client.get("/api/lots", query_string={"q": "  lot lsw  "})
        self.assertEqual([lot["code"] for lot in response.json["lots"]], ["LSW"])

    def test_categories_combine_with_search(self):
        matches = self.client.get("/api/lots?q=LS&category=commuter").json["lots"]
        self.assertEqual(matches, [{"code": "LSW", "categories": ["Commuter"]}])
        shared = self.client.get("/api/lots?q=O/OR&category=resident").json["lots"]
        self.assertEqual(set(shared[0]["categories"]), {"Resident", "Faculty and staff"})

    def test_detail_and_map_link(self):
        response = self.client.get("/lot/O/OR")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Lot O/OR", response.data)
        self.assertIn(MAP_URL.encode(), response.data)

    def test_empty_results_and_clear(self):
        response = self.client.get("/?q=nonexistent")
        self.assertIn(b"No matching lots", response.data)
        self.assertIn(b"Clear filters", response.data)
        self.assertEqual(self.client.get("/?q=%25").status_code, 200)
        self.assertEqual(self.client.get("/api/lots?q=%25").json["lots"], [])

    def test_invalid_inputs(self):
        self.assertEqual(self.client.get("/lot/unknown").status_code, 404)
        response = self.client.get("/api/lots?category=unknown")
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json)

    def test_health_and_repeat_start(self):
        first = self.client.get("/health").json
        second = create_app(self.database).test_client().get("/health").json
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "ok")
        self.assertGreater(first["lots"], 0)


if __name__ == "__main__":
    unittest.main()
