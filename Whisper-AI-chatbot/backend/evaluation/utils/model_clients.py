"""
API clients for keyword extraction models
"""
import os
import json
import time
from typing import Dict, Any, Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class ModelClient:
    """Base class for model API clients"""

    def __init__(self, model_name: str):
        self.model_name = model_name
        self.total_cost = 0.0
        self.total_latency = 0.0
        self.call_count = 0

    def extract_keywords(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> Tuple[Dict[str, Any], float, float]:
        """
        Extract keywords using the model

        Returns:
            (keywords_dict, latency_ms, cost_usd)
        """
        raise NotImplementedError

    def get_stats(self) -> Dict[str, Any]:
        """Get accumulated statistics"""
        return {
            'model': self.model_name,
            'total_calls': self.call_count,
            'total_cost': self.total_cost,
            'total_latency_ms': self.total_latency,
            'avg_latency_ms': self.total_latency / self.call_count if self.call_count > 0 else 0,
            'avg_cost': self.total_cost / self.call_count if self.call_count > 0 else 0,
        }


class AnthropicClient(ModelClient):
    """Client for Anthropic Claude API"""

    def __init__(self, model_name: str = None):
        # Use ANTHROPIC_MODEL from env if not specified
        if model_name is None:
            model_name = os.getenv('ANTHROPIC_MODEL', 'claude-sonnet-4-5-20250929')

        super().__init__(model_name)
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")

        # Lazy import
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=self.api_key)
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")

        # Pricing per 1M tokens
        self.input_price = 3.00 / 1_000_000
        self.output_price = 15.00 / 1_000_000

    def extract_keywords(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> Tuple[Dict[str, Any], float, float]:
        """Extract keywords using Claude"""

        start_time = time.time()

        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=2000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )

            latency_ms = (time.time() - start_time) * 1000

            # Extract keywords from response
            content = response.content[0].text

            # Parse JSON response
            keywords = self._parse_json_response(content)

            # Calculate cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cost = (input_tokens * self.input_price) + (output_tokens * self.output_price)

            # Update stats
            self.total_cost += cost
            self.total_latency += latency_ms
            self.call_count += 1

            return keywords, latency_ms, cost

        except Exception as e:
            print(f"Error calling Anthropic API: {e}")
            raise

    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """Parse JSON from model response"""
        # Try to extract JSON if wrapped in markdown
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        return json.loads(content.strip())


class OpenAIClient(ModelClient):
    """Client for OpenAI API"""

    def __init__(self, model_name: str = None):
        # Use OPENAI_MODEL from env if not specified
        if model_name is None:
            model_name = os.getenv('OPENAI_MODEL', 'gpt-4o')

        super().__init__(model_name)
        self.api_key = os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        # Lazy import
        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=self.api_key)
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")

        # Pricing per 1M tokens (GPT-4o)
        self.input_price = 2.50 / 1_000_000
        self.output_price = 10.00 / 1_000_000

    def extract_keywords(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> Tuple[Dict[str, Any], float, float]:
        """Extract keywords using OpenAI"""

        start_time = time.time()

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,  # Deterministic
                response_format={"type": "json_object"}
            )

            latency_ms = (time.time() - start_time) * 1000

            # Extract keywords from response
            content = response.choices[0].message.content

            # Parse JSON response
            keywords = json.loads(content)

            # Calculate cost
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
            cost = (input_tokens * self.input_price) + (output_tokens * self.output_price)

            # Update stats
            self.total_cost += cost
            self.total_latency += latency_ms
            self.call_count += 1

            return keywords, latency_ms, cost

        except Exception as e:
            print(f"Error calling OpenAI API: {e}")
            raise


class GroqClient(ModelClient):
    """Client for Groq API"""

    def __init__(self, model_name: str = None):
        # Use GROQ_MODEL from env if not specified
        if model_name is None:
            model_name = os.getenv('GROQ_MODEL', 'meta-llama/llama-4-scout-17b-16e-instruct')

        super().__init__(model_name)
        self.api_key = os.getenv('GROQ_API_KEY')
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not found in environment")

        # Lazy import
        try:
            from groq import Groq
            self.client = Groq(api_key=self.api_key)
        except ImportError:
            raise ImportError("groq package not installed. Run: pip install groq")

        # Pricing per 1M tokens (Llama 4 Scout 17B on Groq)
        self.input_price = 0.11 / 1_000_000
        self.output_price = 0.34 / 1_000_000

    def extract_keywords(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> Tuple[Dict[str, Any], float, float]:
        """Extract keywords using Groq"""

        start_time = time.time()

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,  # Deterministic
                response_format={"type": "json_object"}
            )

            latency_ms = (time.time() - start_time) * 1000

            # Extract keywords from response
            content = response.choices[0].message.content

            # Parse JSON response
            keywords = json.loads(content)

            # Calculate cost
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
            cost = (input_tokens * self.input_price) + (output_tokens * self.output_price)

            # Update stats
            self.total_cost += cost
            self.total_latency += latency_ms
            self.call_count += 1

            return keywords, latency_ms, cost

        except Exception as e:
            print(f"Error calling Groq API: {e}")
            raise


def create_clients() -> Dict[str, ModelClient]:
    """Create all model clients"""
    clients = {}

    try:
        clients['anthropic'] = AnthropicClient()
        print("✓ Anthropic client initialized")
    except (ValueError, ImportError) as e:
        print(f"✗ Anthropic client failed: {e}")

    try:
        clients['openai'] = OpenAIClient()
        print("✓ OpenAI client initialized")
    except (ValueError, ImportError) as e:
        print(f"✗ OpenAI client failed: {e}")

    try:
        clients['groq'] = GroqClient()
        print("✓ Groq client initialized")
    except (ValueError, ImportError) as e:
        print(f"✗ Groq client failed: {e}")

    if not clients:
        raise RuntimeError("No model clients could be initialized. Check API keys and installed packages.")

    return clients


if __name__ == "__main__":
    # Test client initialization
    print("Testing model client initialization...")
    clients = create_clients()
    print(f"\nInitialized {len(clients)} clients: {list(clients.keys())}")
