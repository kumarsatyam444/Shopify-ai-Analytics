"""OpenAI LLM client wrapper"""

import json
import logging
from typing import Any, Optional

import openai

logger = logging.getLogger(__name__)


class LLMClient:
    """Wrapper around OpenAI API with structured output"""

    def __init__(self, api_key: str, model: str = "gpt-4-turbo-preview"):
        self.api_key = api_key
        self.model = model
        openai.api_key = api_key

    def call(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        json_mode: bool = True
    ) -> dict[str, Any]:
        """
        Call LLM with structured output

        Args:
            system_prompt: System context
            user_prompt: User request
            temperature: Randomness (0=deterministic, 1=random)
            json_mode: Force JSON output

        Returns:
            Parsed JSON response

        Raises:
            LLMError: On API or parsing errors
        """
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            kwargs = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
            }

            # Use JSON mode for structured output
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = openai.ChatCompletion.create(**kwargs)

            # Extract and parse response
            content = response.choices[0].message.content
            result = json.loads(content)

            logger.debug(f"LLM call successful", extra={
                "model": self.model,
                "tokens": response.usage.total_tokens
            })

            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            raise LLMError(f"Invalid JSON in LLM response: {e}")
        except openai.error.AuthenticationError as e:
            logger.error("OpenAI authentication failed")
            raise LLMError(f"OpenAI authentication failed: {e}")
        except openai.error.RateLimitError as e:
            logger.warning("OpenAI rate limit exceeded")
            raise LLMError(f"OpenAI rate limit exceeded: {e}")
        except openai.error.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise LLMError(f"OpenAI API error: {e}")

    def validate_json_response(self, response: dict, schema: dict) -> tuple[bool, list[str]]:
        """
        Validate response structure against schema

        Args:
            response: Parsed JSON response
            schema: Expected schema (simple key validation)

        Returns:
            (is_valid, error_messages)
        """
        errors = []

        for key, expected_type in schema.items():
            if key not in response:
                errors.append(f"Missing required field: {key}")
            elif expected_type and not isinstance(response[key], expected_type):
                errors.append(
                    f"Field '{key}' has wrong type: expected {expected_type.__name__}, "
                    f"got {type(response[key]).__name__}"
                )

        return len(errors) == 0, errors


class LLMError(Exception):
    """LLM operation failed"""
    pass
