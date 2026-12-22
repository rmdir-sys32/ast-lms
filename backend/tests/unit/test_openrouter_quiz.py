import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.config import Settings
from app.schemas.quiz import QuizResponse
from app.services.extractor import DocumentChunk
from app.services import quiz_generator


def valid_quiz_json() -> str:
    return json.dumps(
        {
            "topic": "Cell biology",
            "questions": [
                {
                    "question": "Which structure contains DNA?",
                    "options": ["Nucleus", "Ribosome", "Membrane", "Cytoplasm"],
                    "correct_option_index": 0,
                    "explanation": "The source states DNA is stored in the nucleus.",
                    "source_excerpt": "DNA is stored in the nucleus.",
                    "difficulty": "medium",
                }
            ],
        }
    )


def completion(content: str):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


class FakeAsyncClient:
    def __init__(self, responses):
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(side_effect=responses))
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None


class OpenRouterQuizTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.config = Settings(
            _env_file=None,
            openrouter_api_key="test-key",
            default_quiz_model="prime-intellect/intellect-4:free",
            fallback_models="backup/model:free, third/model:free",
            openrouter_base_url="https://openrouter.ai/",
        )
        self.source = [DocumentChunk(text="DNA is stored in the nucleus.", location="Page 1")]

    def test_openrouter_settings_parse_models_and_api_base_url(self):
        self.assertEqual(self.config.openrouter_api_base_url, "https://openrouter.ai/api/v1")
        self.assertEqual(self.config.fallback_model_list, ["backup/model:free", "third/model:free"])

    def test_environment_settings_accept_free_default_and_fallbacks(self):
        env = {
            "DEFAULT_QUIZ_MODEL": "google/gemini-2.5-flash:free",
            "FALLBACK_MODELS": "meta-llama/llama-3.3-70b-instruct:free,openrouter/free",
        }
        with patch.dict(os.environ, env, clear=False):
            parsed = Settings(_env_file=None)

        self.assertEqual(parsed.default_quiz_model, env["DEFAULT_QUIZ_MODEL"])
        self.assertEqual(parsed.fallback_model_list, [
            "meta-llama/llama-3.3-70b-instruct:free",
            "openrouter/free",
        ])

    def test_default_model_is_explicitly_free(self):
        parsed = Settings(_env_file=None)

        self.assertEqual(parsed.default_quiz_model, "nvidia/nemotron-3.5-super-vl:free")

    def test_client_uses_openrouter_key_and_attribution_headers(self):
        with patch.object(quiz_generator, "AsyncOpenAI") as sdk:
            quiz_generator.client_for(self.config)

        self.assertEqual(sdk.call_args.kwargs["api_key"], "test-key")
        self.assertEqual(sdk.call_args.kwargs["base_url"], "https://openrouter.ai/api/v1")
        self.assertEqual(
            sdk.call_args.kwargs["default_headers"],
            {"HTTP-Referer": "http://localhost:3000", "X-OpenRouter-Title": "AST LMS"},
        )

    def test_markdown_wrapped_json_is_validated(self):
        parsed = quiz_generator.parse_quiz_response(f"```json\n{valid_quiz_json()}\n```")

        self.assertIsInstance(parsed, QuizResponse)
        self.assertEqual(parsed.questions[0].correct_option_index, 0)

    async def test_request_uses_override_schema_routing_and_fallbacks(self):
        fake_client = FakeAsyncClient([completion(valid_quiz_json())])
        with patch.object(quiz_generator, "client_for", return_value=fake_client):
            result = await quiz_generator.generate_quiz(
                self.source,
                num_questions=1,
                difficulty="medium",
                model="custom/model:free",
                config=self.config,
            )

        self.assertEqual(result.topic, "Cell biology")
        request = fake_client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], "custom/model:free")
        self.assertEqual(request["max_tokens"], 4096)
        self.assertTrue(request["response_format"]["json_schema"]["strict"])
        self.assertEqual(
            request["extra_body"],
            {
                "provider": {"require_parameters": True},
                "models": ["custom/model:free", "backup/model:free", "third/model:free"],
            },
        )

    async def test_nemotron_uses_bounded_reasoning_budget(self):
        fake_client = FakeAsyncClient([completion(valid_quiz_json())])
        with patch.object(quiz_generator, "client_for", return_value=fake_client):
            await quiz_generator.generate_quiz(
                self.source,
                num_questions=1,
                difficulty="medium",
                config=Settings(_env_file=None, default_quiz_model="nvidia/nemotron-3.5-super-vl:free"),
            )

        request = fake_client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["max_tokens"], 8192)
        self.assertEqual(
            request["extra_body"]["provider"]["options"],
            {"nvidia": {"reasoning_budget": 512}},
        )

    async def test_raw_provider_reply_is_available_before_schema_validation(self):
        fake_client = FakeAsyncClient([completion("not valid quiz json")])
        saved = []
        with patch.object(quiz_generator, "client_for", return_value=fake_client):
            with self.assertRaises(quiz_generator.QuizGenerationError):
                await quiz_generator.generate_quiz(
                    self.source,
                    num_questions=1,
                    difficulty="medium",
                    config=self.config,
                    on_response=saved.append,
                )

        self.assertEqual(saved[0].content, "not valid quiz json")

    def test_paid_default_or_fallback_is_rejected(self):
        with self.assertRaises(ValueError):
            Settings(_env_file=None, default_quiz_model="google/gemini-3.8-flash")
        with self.assertRaises(ValueError):
            Settings(_env_file=None, fallback_models="google/gemini-3.8-flash")

    async def test_paid_per_request_override_is_rejected_before_provider_call(self):
        fake_client = FakeAsyncClient([completion(valid_quiz_json())])
        with patch.object(quiz_generator, "client_for", return_value=fake_client):
            with self.assertRaises(quiz_generator.QuizModelPolicyError):
                await quiz_generator.generate_quiz(
                    self.source,
                    num_questions=1,
                    difficulty="medium",
                    model="google/gemini-3.8-flash",
                    config=self.config,
                )
        fake_client.chat.completions.create.assert_not_awaited()

    async def test_429_is_retried_with_exponential_backoff(self):
        class FakeRateLimitError(Exception):
            pass

        fake_client = FakeAsyncClient([FakeRateLimitError(), completion(valid_quiz_json())])
        with (
            patch.object(quiz_generator, "client_for", return_value=fake_client),
            patch.object(quiz_generator, "RateLimitError", FakeRateLimitError),
            patch.object(quiz_generator.asyncio, "sleep", new_callable=AsyncMock) as sleep,
        ):
            await quiz_generator.generate_quiz(
                self.source,
                num_questions=1,
                difficulty="medium",
                config=self.config,
            )

        self.assertEqual(fake_client.chat.completions.create.await_count, 2)
        sleep.assert_awaited_once_with(1)


if __name__ == "__main__":
    unittest.main()
