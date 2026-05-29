import unittest

from bot import (
    build_promo_message,
    build_join_channel_button_data,
    build_webhook_path,
    build_webhook_url,
    extract_command_args,
    is_admin,
    is_admin_user,
    normalize_email,
    registration_step_for_user,
    text_is_command,
)


class BotHelpersTest(unittest.TestCase):
    def test_normalize_email_lowercases_and_trims(self):
        self.assertEqual(normalize_email("  CLIENT@EXAMPLE.COM "), "client@example.com")

    def test_build_promo_message_contains_code(self):
        self.assertEqual(
            build_promo_message("DROP20"),
            "🔥 Твій секретний промокод: DROP20\n\nВикористай його, поки пропозиція активна.",
        )

    def test_is_admin_compares_chat_id_as_int(self):
        self.assertTrue(is_admin(12345, "12345"))
        self.assertFalse(is_admin(12345, "67890"))
        self.assertFalse(is_admin(12345, "not-a-number"))

    def test_is_admin_user_accepts_numeric_id_or_username(self):
        self.assertTrue(is_admin_user(12345, "someone", "12345", "ekaterinaekat"))
        self.assertTrue(is_admin_user(67890, "ekaterinaekat", "", "@ekaterinaekat"))
        self.assertFalse(is_admin_user(67890, "other", "", "@ekaterinaekat"))

    def test_text_is_command_supports_cyrillic_commands(self):
        self.assertTrue(text_is_command("/розсилка текст", "розсилка"))
        self.assertTrue(text_is_command("/промокод", "промокод"))
        self.assertFalse(text_is_command("/промокодити", "промокод"))

    def test_extract_command_args_returns_text_after_command(self):
        self.assertEqual(extract_command_args("/розсилка Привіт усім", "розсилка"), "Привіт усім")
        self.assertEqual(extract_command_args("/список", "список"), "")

    def test_build_webhook_path_uses_secret_token_part(self):
        self.assertEqual(
            build_webhook_path("123456:ABC-DEF"),
            "/webhook/123456-ABC-DEF",
        )

    def test_build_webhook_url_joins_base_and_path(self):
        self.assertEqual(
            build_webhook_url("https://example.com/", "/webhook/token"),
            "https://example.com/webhook/token",
        )

    def test_build_join_channel_button_data_returns_button_for_https_link(self):
        self.assertEqual(
            build_join_channel_button_data("https://t.me/+secret"),
            {"text": "🔐 Вступити в канал", "url": "https://t.me/+secret"},
        )

    def test_build_join_channel_button_data_ignores_missing_link(self):
        self.assertIsNone(build_join_channel_button_data("Додай CHANNEL_LINK у змінні середовища"))

    def test_registration_step_for_user_detects_missing_name_or_email(self):
        self.assertEqual(registration_step_for_user(None), "needs_name")
        self.assertEqual(registration_step_for_user({"name": "", "email": ""}), "needs_name")
        self.assertEqual(registration_step_for_user({"name": "Евген", "email": ""}), "needs_email")
        self.assertEqual(registration_step_for_user({"name": "Евген", "email": "test@example.com"}), "complete")


if __name__ == "__main__":
    unittest.main()
