from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from lab06.app import create_app


class GameApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.save = Path(self.temp.name) / "heroes.json"
        self.client = self.enterContext(TestClient(create_app(self.save)))
        self.base = "/api/v1"

    def create_hero(self, name="Merlin", hero_class="mage"):
        return self.client.post(f"{self.base}/heroes", json={"name": name, "heroClassCode": hero_class})

    def test_catalog_docs_create_and_persistent_get(self):
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertIn(f"{self.base}/heroes", self.client.get("/openapi").json()["paths"])
        self.assertEqual(len(self.client.get(f"{self.base}/hero-classes").json()), 3)
        self.assertGreater(len(self.client.get(f"{self.base}/locations").json()), 0)
        self.assertGreater(len(self.client.get(f"{self.base}/tactics").json()), 0)
        self.assertGreater(len(self.client.get(f"{self.base}/shop/items").json()), 0)
        created = self.create_hero("Мерлин", "mage")
        self.assertEqual(created.status_code, 201)
        self.assertTrue(created.headers["Location"].startswith(f"{self.base}/heroes/"))
        self.assertEqual(self.client.get(created.headers["Location"]).json()["name"], "Мерлин")
        with TestClient(create_app(self.save)) as restarted:
            self.assertEqual(restarted.get(created.headers["Location"]).json()["name"], "Мерлин")

    def test_purchase_sale_equipment_and_state(self):
        self.create_hero("Archer", "ranger")
        path = f"{self.base}/heroes/Archer"
        bought = self.client.post(f"{path}/purchases", json={"itemCode": "chainmail"})
        self.assertEqual(bought.status_code, 200)
        self.assertEqual(bought.json()["goldChange"], -40)
        self.assertEqual(bought.json()["hero"]["inventory"][0]["inventoryIndex"], 0)
        equipped = self.client.post(f"{path}/equipment-changes", json={"inventoryIndex": 0})
        self.assertEqual(equipped.status_code, 200)
        self.assertEqual(equipped.json()["hero"]["armor"]["code"], "chainmail")
        sold = self.client.post(f"{path}/sales", json={"inventoryIndex": 0})
        self.assertEqual(sold.status_code, 200)
        self.assertEqual(sold.json()["goldChange"], 15)
        self.assertEqual(sold.json()["hero"]["gold"], 25)

    def test_expedition_and_journal(self):
        self.create_hero()
        path = f"{self.base}/heroes/Merlin/expeditions"
        self.assertEqual(self.client.get(path).json(), [])
        result = self.client.post(path, json={"locationCode": "forest", "tacticCode": "balanced"})
        self.assertEqual(result.status_code, 200, result.text)
        expedition = result.json()["expedition"]
        self.assertEqual(expedition["locationCode"], "forest")
        self.assertTrue(expedition["seed"].isdigit())
        self.assertIn(expedition["battle"]["outcome"], ("victory", "defeat"))
        self.assertEqual(len(self.client.get(path).json()), 1)

    def test_errors_are_consistent_and_do_not_mutate_state(self):
        for name in ("   ", "bad!", "x" * 21):
            response = self.create_hero(name)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["code"], "VALIDATION_ERROR")
            self.assertTrue(response.json()["fields"])
        self.assertEqual(self.create_hero("Valid", "unknown").json()["code"], "UNKNOWN_CODE")
        self.assertEqual(self.client.get(f"{self.base}/heroes/Missing").json()["code"], "HERO_NOT_FOUND")
        self.create_hero("Valid", "warrior")
        self.assertEqual(self.create_hero("Valid").status_code, 409)
        path = f"{self.base}/heroes/Valid"
        self.assertEqual(self.client.post(f"{path}/purchases", json={"itemCode": "iron-sword"}).json()["code"], "INSUFFICIENT_GOLD")
        self.client.post(f"{path}/purchases", json={"itemCode": "chainmail"})
        bad_sale = self.client.post(f"{path}/sales", json={"inventoryIndex": 1})
        self.assertEqual(bad_sale.status_code, 400)
        self.assertEqual(bad_sale.json()["code"], "INVALID_INVENTORY_INDEX")
        self.assertEqual(len(self.client.get(path).json()["inventory"]), 1)
        self.assertEqual(self.client.post(f"{path}/sales", json={"inventoryIndex": -1}).json()["code"], "VALIDATION_ERROR")


if __name__ == "__main__":
    unittest.main()
