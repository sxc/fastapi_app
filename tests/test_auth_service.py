"""P1 回归：非 ASCII 密码曾让 /auth/login 返回 500。

当前实现把密码 encode 成 bytes 后做 PBKDF2，再以 compare_digest 比较
哈希；中文或变音字母密码只会返回 False，不会抛 TypeError 变成 500。
"""
import unittest

from app.database import init_db
from app.services.auth_service import authenticate_user


class NonAsciiPasswordRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()

    def test_non_ascii_password_is_rejected_instead_of_raising(self):
        for password in ("密码", "pässwörd", "パスワード"):
            with self.subTest(password=password):
                self.assertFalse(authenticate_user("admin", password))

    def test_correct_password_still_authenticates(self):
        self.assertTrue(authenticate_user("admin", "secret"))

    def test_wrong_ascii_password_is_rejected(self):
        self.assertFalse(authenticate_user("admin", "wrong"))


if __name__ == "__main__":
    unittest.main()
