"""role=admin 才能删除商品的回归用例。

约束：只给 DELETE 加守卫，其他端点的行为与响应结构保持不变。
"""
import unittest

from fastapi import HTTPException

from app.auth import CurrentUser, get_user_role, require_admin
from app.database import init_db


class AdminDeleteGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()

    def test_admin_role_passes(self):
        user = CurrentUser(username="admin")
        self.assertEqual(require_admin(user), user)

    def test_non_admin_role_gets_403_not_401(self):
        for username in ("viewer", "editor", "unconfigured_user"):
            with self.subTest(username=username):
                with self.assertRaises(HTTPException) as ctx:
                    require_admin(CurrentUser(username=username))
                self.assertEqual(ctx.exception.status_code, 403)
                self.assertEqual(ctx.exception.detail, "Admin role required")

    def test_unconfigured_user_defaults_to_viewer(self):
        self.assertEqual(get_user_role("admin"), "admin")
        self.assertEqual(get_user_role("nobody"), "viewer")


if __name__ == "__main__":
    unittest.main()
