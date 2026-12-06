"""HTTP-level CRUD tests for the database-backed Products API."""
import unittest

from fastapi.testclient import TestClient

from app.database import engine, init_db
from app.main import app


class ProductCrudTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # products.db is gitignored; a fresh checkout has no table yet.
        init_db()

    @classmethod
    def tearDownClass(cls) -> None:
        engine.dispose()

    def setUp(self) -> None:
        self.client = TestClient(app)
        response = self.client.post(
            "/auth/login", json={"username": "admin", "password": "secret"}
        )
        self.assertEqual(response.status_code, 200)
        self.headers = {"X-Token": response.json()["access_token"]}

    def _create_product(self, **overrides) -> dict:
        payload = {
            "name": "CRUD Test Product",
            "price": 12.5,
            "description": "created by test",
        }
        payload.update(overrides)
        response = self.client.post("/products", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        product = response.json()
        self.addCleanup(
            self.client.delete, f"/products/{product['id']}", headers=self.headers
        )
        return product

    def test_create_persists_product(self) -> None:
        payload = {
            "name": "Create Test Product",
            "price": 9.99,
            "description": "created",
        }
        created = self._create_product(**payload)
        self.assertIsInstance(created["id"], int)
        for field, value in payload.items():
            self.assertEqual(created[field], value)

        reread = self.client.get(f"/products/{created['id']}", headers=self.headers)
        self.assertEqual(reread.status_code, 200)
        self.assertEqual(reread.json(), created)

    def test_create_rejects_invalid_payload(self) -> None:
        response = self.client.post(
            "/products",
            json={"name": "X", "price": 0, "description": "bad"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)

    def test_create_rejects_missing_description(self) -> None:
        response = self.client.post(
            "/products",
            json={"name": "No Description", "price": 1.0},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)

    def test_list_includes_created_product(self) -> None:
        product = self._create_product()
        response = self.client.get("/products", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.json()]
        self.assertIn(product["id"], ids)
        self.assertEqual(ids, sorted(ids))

    def _all_ids(self) -> list[int]:
        response = self.client.get("/products", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.json()]

    def _seed_page(self) -> None:
        for i in range(3):
            self._create_product(name=f"Page Product {i}")

    def test_list_without_params_is_not_truncated(self) -> None:
        self._seed_page()
        all_ids = self._all_ids()
        response = self.client.get("/products?limit=9999", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.json()], all_ids)

    def test_list_respects_limit(self) -> None:
        self._seed_page()
        all_ids = self._all_ids()
        response = self.client.get("/products?limit=2", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.json()], all_ids[:2])

    def test_list_respects_skip(self) -> None:
        self._seed_page()
        all_ids = self._all_ids()
        response = self.client.get("/products?skip=1", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.json()], all_ids[1:])

    def test_list_respects_skip_and_limit(self) -> None:
        self._seed_page()
        all_ids = self._all_ids()
        response = self.client.get("/products?skip=1&limit=2", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.json()], all_ids[1:3])

    def test_list_skip_beyond_end_returns_empty(self) -> None:
        response = self.client.get("/products?skip=999999", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_list_rejects_invalid_pagination(self) -> None:
        for query in ("skip=-1", "limit=0", "limit=-1", "skip=abc", "limit=abc"):
            with self.subTest(query=query):
                response = self.client.get(f"/products?{query}", headers=self.headers)
                self.assertEqual(response.status_code, 422)

    def test_get_product_and_missing_product(self) -> None:
        product = self._create_product()
        response = self.client.get(f"/products/{product['id']}", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), product)

        missing = self.client.get("/products/999999", headers=self.headers)
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json(), {"detail": "Product with id 999999 not found"})

    def test_update_persists_changes(self) -> None:
        product = self._create_product()
        changes = {
            "name": "Updated Test Product",
            "price": 42.0,
            "description": "updated",
        }
        response = self.client.put(
            f"/products/{product['id']}", json=changes, headers=self.headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], product["id"])
        for field, value in changes.items():
            self.assertEqual(response.json()[field], value)

        reread = self.client.get(f"/products/{product['id']}", headers=self.headers)
        self.assertEqual(reread.status_code, 200)
        for field, value in changes.items():
            self.assertEqual(reread.json()[field], value)

        missing = self.client.put(
            "/products/999999", json=changes, headers=self.headers
        )
        self.assertEqual(missing.status_code, 404)

    def test_delete_removes_product(self) -> None:
        product = self._create_product()
        product_id = product["id"]
        response = self.client.delete(f"/products/{product_id}", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Product deleted"})

        self.assertEqual(
            self.client.get(f"/products/{product_id}", headers=self.headers).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(f"/products/{product_id}", headers=self.headers).status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
