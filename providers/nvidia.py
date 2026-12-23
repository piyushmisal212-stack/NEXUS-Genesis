
from typing import Iterator
from openai import OpenAI

from providers.base import AIProvider

from config import (
    NVIDIA_API_KEY,
    NVIDIA_BASE_URL,
    NVIDIA_MODEL,
    TEMPERATURE,
    MAX_TOKENS,
    REQUEST_TIMEOUT
)


class NVIDIAProvider(AIProvider):

    def __init__(self):

        self.client = OpenAI(
            base_url=NVIDIA_BASE_URL,
            api_key=NVIDIA_API_KEY,
            timeout=REQUEST_TIMEOUT,
            max_retries=2
        )

        self.model = NVIDIA_MODEL

    def generate(
        self,
        messages: list[dict]
    ) -> Iterator[str]:

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            stream=True
        )

        try:
            for chunk in response:

                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if content:
                    yield content

        finally:
            response.close()
