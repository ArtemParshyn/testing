import json
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from booking.ai import PASSPORT_LINK, get_guest_reply


class BookingViewsTests(TestCase):
    def test_index_contains_required_controls(self):
        response = self.client.get(reverse("booking:index"))
        self.assertContains(response, "Статус паспорта")
        self.assertContains(response, "Сообщение гостя")
        self.assertContains(response, "Получить ответ ИИ")

    @patch("booking.views.get_guest_reply", return_value="Сначала предоставьте паспорт.")
    def test_answer_passes_missing_passport_context(self, mocked_reply):
        response = self.client.post(
            reverse("booking:answer"),
            data=json.dumps({"message": "Как мне заселиться?", "passport_received": False}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        mocked_reply.assert_called_once_with("Как мне заселиться?", False)

    @patch("booking.views.get_guest_reply", return_value="Паспорт принят. Далее — залог.")
    def test_answer_passes_received_passport_context(self, mocked_reply):
        response = self.client.post(
            reverse("booking:answer"),
            data=json.dumps({"message": "Что мне делать дальше?", "passport_received": True}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        mocked_reply.assert_called_once_with("Что мне делать дальше?", True)

    @override_settings(OPENROUTER_API_KEY="")
    def test_missing_api_key_has_clear_error(self):
        response = self.client.post(
            reverse("booking:answer"),
            data=json.dumps({"message": "Привет", "passport_received": False}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 503)
        self.assertIn("OPENROUTER_API_KEY", response.json()["error"])

    def test_empty_message_is_rejected(self):
        response = self.client.post(
            reverse("booking:answer"),
            data=json.dumps({"message": " ", "passport_received": False}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)


@override_settings(
    OPENROUTER_API_KEY="test-key",
    OPENROUTER_MODEL="test-model",
    OPENROUTER_SITE_URL="https://example.test",
    OPENROUTER_APP_NAME="Test App",
)
class AIServiceTests(TestCase):
    @patch("booking.ai.OpenAI")
    def test_missing_passport_is_sent_to_real_model_client(self, openai_class):
        openai_class.return_value.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Ответ модели"))]
        )

        result = get_guest_reply("Как мне заселиться?", False)

        self.assertEqual(result, "Ответ модели")
        openai_class.assert_called_once_with(
            base_url="https://openrouter.ai/api/v1",
            api_key="test-key",
            default_headers={
                "X-OpenRouter-Title": "Test App",
                "HTTP-Referer": "https://example.test",
            },
        )
        call = openai_class.return_value.chat.completions.create.call_args.kwargs
        self.assertEqual(call["model"], "test-model")
        self.assertEqual(call["messages"][1], {"role": "user", "content": "Как мне заселиться?"})
        self.assertIn("ПАСПОРТ НЕ ПОЛУЧЕН", call["messages"][0]["content"])
        self.assertIn(PASSPORT_LINK, call["messages"][0]["content"])

    @patch("booking.ai.OpenAI")
    def test_received_passport_is_sent_to_real_model_client(self, openai_class):
        openai_class.return_value.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Ответ модели"))]
        )

        get_guest_reply("Что мне делать дальше?", True)

        call = openai_class.return_value.chat.completions.create.call_args.kwargs
        self.assertIn("ПАСПОРТ ПОЛУЧЕН", call["messages"][0]["content"])
        self.assertIn("оплата залога", call["messages"][0]["content"])
