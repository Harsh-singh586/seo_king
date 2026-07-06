import httpx

OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"


class ArticleGenerationError(Exception):
    pass


def call_openai_chat(
    messages: list[dict], settings, temperature: float = 0.7, response_format: dict | None = None
) -> str:
    if not settings.openai_api_key:
        raise ArticleGenerationError("OPENAI_API_KEY is not configured.")

    payload = {"model": settings.openai_model, "messages": messages, "temperature": temperature}
    if response_format is not None:
        payload["response_format"] = response_format
    try:
        with httpx.Client(timeout=90) as client:
            response = client.post(
                OPENAI_CHAT_COMPLETIONS_URL,
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json=payload,
            )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ArticleGenerationError(f"OpenAI API error: {exc.response.status_code}") from exc
    except httpx.HTTPError as exc:
        raise ArticleGenerationError(f"Could not reach OpenAI API: {exc}") from exc

    return response.json()["choices"][0]["message"]["content"]
