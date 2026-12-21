# OpenRouter free model picker

Snapshot from OpenRouter's live `GET /api/v1/models` catalog on **2026-12-22**. Free model IDs and providers change, so check the [live model catalog](https://openrouter.ai/models) before relying on a slug. This file lists chat-capable IDs marked `:free`, plus the `openrouter/free` automatic router. Media-only IDs that happen to show zero pricing are omitted because they are not quiz chat models.

## How to read the columns

- **Input** is the model API's native input modality list. `image`, `video`, or `audio` means it accepts that kind of content in addition to text. OpenRouter's model metadata does not advertise a separate `file` modality here.
- **PDF/DOCX/TXT in this LMS** works through the backend extractor: it saves the uploaded file, extracts its text, and sends text to the model. These document uploads do not require a model with native image or video input.
- **Context** is the model's maximum input context, in tokens. **Output cap** is the catalog's `top_provider.max_completion_tokens`; provider-specific limits can be lower. `—` means the catalog does not publish a cap.
- **Strict schema** reports whether the catalog advertises `structured_outputs`. **JSON format** reports `response_format`. JSON mode and strict JSON Schema are different capabilities.
- This LMS sends strict JSON Schema and sets `provider.require_parameters: true`. Models marked **No** under Strict schema are expected to be excluded or rejected by the current quiz endpoint. The server still validates every response.

## Free entries with native multimodal input

| Model ID | Input | Context | Output cap | Strict schema | JSON format |
| --- | --- | ---: | ---: | :---: | :---: |
| [`google/gemma-4-26b-a4b-it:free`](https://openrouter.ai/google/gemma-4-26b-a4b-it%3Afree) | text, image, video | 262,144 | 32,768 | No | Yes |
| [`google/gemma-4-31b-it:free`](https://openrouter.ai/google/gemma-4-31b-it%3Afree) | text, image, video | 262,144 | 32,768 | No | Yes |
| [`nvidia/nemotron-3.5-super-vl:free`](https://openrouter.ai/nvidia/nemotron-3.5-super-vl%3Afree) | text, image, video | 1,000,000 | 131,072 | Yes | Yes |
| [`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`](https://openrouter.ai/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning%3Afree) | text, audio, image, video | 256,000 | 65,536 | No | No |
| [`openrouter/free`](https://openrouter.ai/openrouter/free) | text, image | 200,000 | — | Yes* | Yes* |

`openrouter/free` is a router that picks a free model dynamically; its capabilities can change with the selected model. `*` means the top-level API metadata advertises the parameter, but provider/model selection is dynamic.

## Free text-input models

| Model ID | Context | Output cap | Strict schema | JSON format |
| --- | ---: | ---: | :---: | :---: |
| [`~recursive/flint-latest:free`](https://openrouter.ai/%7Erecursive/flint-latest%3Afree) | 262,144 | 235,929 | No | Yes |
| [`~z-ai/glm-latest:free`](https://openrouter.ai/%7Ez-ai/glm-latest%3Afree) | 1,048,576 | 943,718 | Yes | Yes |
| [`liquid/lfm-3-1.7b:free`](https://openrouter.ai/liquid/lfm-3-1.7b%3Afree) | 262,144 | 8,192 | Yes | Yes |
| [`nvidia/nemotron-3.5-lightning:free`](https://openrouter.ai/nvidia/nemotron-3.5-lightning%3Afree) | 1,000,000 | 65,536 | No | No |
| [`nvidia/nemotron-3-ultra-550b-a55b:free`](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b%3Afree) | 1,000,000 | 65,536 | No | No |
| [`prime-intellect/intellect-4:free`](https://openrouter.ai/prime-intellect/intellect-4%3Afree) | 1,048,576 | 131,072 | Yes | Yes |
| [`recursive/flint-v1.1:free`](https://openrouter.ai/recursive/flint-v1.1%3Afree) | 262,144 | 235,929 | No | Yes |
| [`scaledown/toolcall:free`](https://openrouter.ai/scaledown/toolcall%3Afree) | 1,000,000 | 900,000 | No | No |
| [`scaledown/toolcall-fast:free`](https://openrouter.ai/scaledown/toolcall-fast%3Afree) | 100,000 | 90,000 | No | No |
| [`z-ai/glm-5.3:free`](https://openrouter.ai/z-ai/glm-5.3%3Afree) | 1,048,576 | 943,718 | Yes | Yes |

## Try a model

Edit `backend/.env`, then restart the backend so settings reload:

```dotenv
DEFAULT_QUIZ_MODEL=prime-intellect/intellect-4:free
```

Or use a one-request `model` override on `POST /api/v1/quizzes/generate`. OpenRouter's free endpoints can return `429` under load; the backend retries with short exponential backoff. A live smoke test of `prime-intellect/intellect-4:free` returned `429` during this snapshot, so it is catalog-listed but not verified as currently available to this account. The paid Gemini model smoke test succeeded.

Official references: [Models API](https://openrouter.ai/docs/api/api-reference/models/list), [structured outputs and provider support](https://openrouter.ai/docs/guides/features/structured-outputs), and [OpenRouter model catalog](https://openrouter.ai/models).
