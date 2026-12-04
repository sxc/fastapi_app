"""P1 回归：非 ASCII 密码曾让 /auth/login 返回 500。

secrets.compare_digest() 比较 str 时只接受 ASCII，中文或变音字母密码
会抛 TypeError 而不是返回 False，异常冒到路由层就变成 500。
修复方式：两边先 encode 成 bytes 再比较（仍是常数时间比较）。
"""
import unittest

from app.services.auth_service import authenticate_user


class NonAsciiPasswordRegressionTest(unittest.TestCase):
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
