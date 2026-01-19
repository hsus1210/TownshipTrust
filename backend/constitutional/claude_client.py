"""Claude API client wrapper for constitutional analysis."""

import json
import os
from typing import Optional

from anthropic import Anthropic


class ClaudeClient:
    """Wrapper for Claude API interactions."""

    def __init__(self, api_key: str = None, model: str = None):
        """
        Initialize the Claude client.

        Args:
            api_key: Anthropic API key (uses ANTHROPIC_API_KEY env var if not provided)
            model: Model to use (defaults to claude-sonnet-4-20250514)
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Anthropic API key required. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )

        self.client = Anthropic(api_key=self.api_key)
        self.model = model or "claude-sonnet-4-20250514"

    def analyze(
        self,
        prompt: str,
        document_text: str,
        max_tokens: int = 4096,
        temperature: float = 0.3
    ) -> Optional[dict]:
        """
        Send document for constitutional analysis.

        Args:
            prompt: The analysis prompt template (with {document_text} placeholder)
            document_text: The document text to analyze
            max_tokens: Maximum response tokens
            temperature: Response temperature (lower = more deterministic)

        Returns:
            Parsed JSON response from Claude, or None on error
        """
        # Substitute document text into prompt
        full_prompt = prompt.format(document_text=document_text)

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {
                        "role": "user",
                        "content": full_prompt
                    }
                ]
            )

            # Extract text content
            content = response.content[0].text

            # Try to parse as JSON
            # Handle case where response might have markdown code blocks
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()

            return json.loads(content)

        except json.JSONDecodeError as e:
            print(f"Failed to parse Claude response as JSON: {e}")
            print(f"Raw response: {content[:500]}...")
            return None
        except Exception as e:
            print(f"Claude API error: {e}")
            return None

    def analyze_with_system(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3
    ) -> Optional[dict]:
        """
        Send analysis request with separate system and user prompts.

        Args:
            system_prompt: System prompt defining the AI's role
            user_prompt: User prompt with the document and instructions
            max_tokens: Maximum response tokens
            temperature: Response temperature

        Returns:
            Parsed JSON response from Claude, or None on error
        """
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ]
            )

            content = response.content[0].text

            # Extract JSON from potential markdown formatting
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()

            return json.loads(content)

        except json.JSONDecodeError as e:
            print(f"Failed to parse Claude response as JSON: {e}")
            return None
        except Exception as e:
            print(f"Claude API error: {e}")
            return None

    def get_model_info(self) -> dict:
        """Get information about the configured model."""
        return {
            "model": self.model,
            "provider": "anthropic"
        }
