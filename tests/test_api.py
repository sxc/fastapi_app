"""HTTP-level tests: health, login, authentication and admin-only delete."""
import unittest

from fastapi.testclient import TestClient

from app.database import engine, init_db
from app.main import app
from app.services.auth_service import create_token


class ApiSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # products.db is gitignored; a fresh checkout has no table yet.
        init_db()

    @classmethod
    def tearDownClass(cls) -> None:
        engine.dispose()

    def setUp(self) -> None:
        self.client = TestClient(app)

    def _token(self) -> str:
        response = self.client.post(
            "/auth/login", json={"username": "admin", "password": "secret"}
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["access_token"]

    def _non_admin_token(self) -> str:
        # users 表里只有 admin，铸造一个 viewer token 才能经 HTTP 触发 403 分支。
        return create_token("viewer")

    def test_health_is_public(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_login_returns_bearer_token(self) -> None:
        response = self.client.post(
            "/auth/login", json={"username": "admin", "password": "secret"}
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["token_type"], "bearer")
        self.assertEqual(body["expires_in"], 3600)
        self.assertTrue(body["access_token"])

    def test_login_rejects_wrong_password(self) -> None:
        response = self.client.post(
            "/auth/login", json={"username": "admin", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Invalid username or password"})
        self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_login_requires_password(self) -> None:
        response = self.client.post("/auth/login", json={"username": "admin"})
        self.assertEqual(response.status_code, 422)

    def test_logout_invalidates_token(self) -> None:
        headers = {"X-Token": self._token()}
        self.assertEqual(self.client.get("/products", headers=headers).status_code, 200)
        response = self.client.post("/auth/logout", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Logged out"})
        self.assertEqual(self.client.get("/products", headers=headers).status_code, 401)

    def test_logout_requires_authentication(self) -> None:
        response = self.client.post("/auth/logout")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Not authenticated"})
        self.assertEqual(
            self.client.post("/auth/logout", headers={"X-Token": "invalid"}).status_code,
            401,
        )

    def test_logout_via_bearer_invalidates_token(self) -> None:
        token = self._token()
        headers = {"Authorization": f"Bearer {token}"}
        self.assertEqual(self.client.post("/auth/logout", headers=headers).status_code, 200)
        self.assertEqual(self.client.get("/products", headers={"X-Token": token}).status_code, 401)

    def test_logout_twice_is_rejected(self) -> None:
        headers = {"X-Token": self._token()}
        self.assertEqual(self.client.post("/auth/logout", headers=headers).status_code, 200)
        response = self.client.post("/auth/logout", headers=headers)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Invalid or expired token"})

    def test_logout_only_invalidates_current_token(self) -> None:
        first, second = self._token(), self._token()
        self.assertEqual(
            self.client.post("/auth/logout", headers={"X-Token": first}).status_code, 200
        )
        self.assertEqual(
            self.client.get("/products", headers={"X-Token": first}).status_code, 401
        )
        self.assertEqual(
            self.client.get("/products", headers={"X-Token": second}).status_code, 200
        )

    def test_products_requires_token(self) -> None:
        response = self.client.get("/products")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Not authenticated"})
        self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_products_rejects_invalid_token(self) -> None:
        response = self.client.get("/products", headers={"X-Token": "invalid"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Invalid or expired token"})

    def test_products_accepts_x_token(self) -> None:
        response = self.client.get("/products", headers={"X-Token": self._token()})
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)

    def test_products_accepts_bearer_token(self) -> None:
        response = self.client.get(
            "/products", headers={"Authorization": f"Bearer {self._token()}"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)

    def test_create_product_requires_token(self) -> None:
        response = self.client.post(
            "/products",
            json={"name": "Test Product", "price": 1.0, "description": "x"},
        )
        self.assertEqual(response.status_code, 401)

    # Use a non-existent id: a regressed guard cannot delete real data.
    def test_delete_requires_token(self) -> None:
        response = self.client.delete("/products/999999")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Not authenticated"})

    def test_delete_rejects_invalid_token(self) -> None:
        response = self.client.delete(
            "/products/999999", headers={"X-Token": "invalid"}
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Invalid or expired token"})

    def test_delete_forbidden_for_non_admin(self) -> None:
        response = self.client.delete(
            "/products/999999", headers={"X-Token": self._non_admin_token()}
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"detail": "Admin role required"})

    def test_non_admin_can_read_products(self) -> None:
        response = self.client.get(
            "/products", headers={"X-Token": self._non_admin_token()}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)

    def test_delete_succeeds_for_admin(self) -> None:
        headers = {"X-Token": self._token()}
        created = self.client.post(
            "/products",
            json={"name": "Auth Test Product", "price": 1.0, "description": "x"},
            headers=headers,
        )
        self.assertEqual(created.status_code, 201)
        product_id = created.json()["id"]
        self.addCleanup(self.client.delete, f"/products/{product_id}", headers=headers)

        response = self.client.delete(f"/products/{product_id}", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Product deleted"})
        self.assertEqual(
            self.client.get(f"/products/{product_id}", headers=headers).status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
