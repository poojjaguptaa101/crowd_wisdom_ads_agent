import os
import time
import logging
from openai import OpenAI
from src import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FallbackClient")

class FallbackLLMClient:
    def __init__(self):
        # OpenRouter client configuration
        self.openrouter_key = config.OPENROUTER_API_KEY
        self.openrouter_url = config.OPENROUTER_BASE_URL
        self.openrouter_model = config.LLM_MODEL
        
        # NVIDIA client configuration
        self.nvidia_key = os.getenv("NVIDIA_API_KEY")
        self.nvidia_url = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
        self.nvidia_model = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-70b-instruct")

    def execute_chat_completion(self, messages, temperature=0.3, response_format=None, span=None):
        """
        Executes a chat completion.
        Attempts OpenRouter with exponential backoff.
        Falls back to NVIDIA Build on failure.
        """
        # Try OpenRouter first
        if self.openrouter_key and not self.openrouter_key.startswith("your_"):
            try:
                client = OpenAI(base_url=self.openrouter_url, api_key=self.openrouter_key)
                return self._call_with_retry(
                    client=client,
                    model=self.openrouter_model,
                    messages=messages,
                    temperature=temperature,
                    response_format=response_format,
                    provider_name="OpenRouter",
                    span=span
                )
            except Exception as e:
                logger.error(f"OpenRouter call failed: {e}. Attempting NVIDIA Build fallback...")
                if span:
                    span.log_retry(1, f"OpenRouter failed: {e}")
        else:
            logger.warning("OpenRouter API key not set or invalid. Skipping directly to NVIDIA Build client.")

        # Try NVIDIA Build fallback
        if self.nvidia_key and not self.nvidia_key.startswith("your_"):
            try:
                client = OpenAI(base_url=self.nvidia_url, api_key=self.nvidia_key)
                return self._call_with_retry(
                    client=client,
                    model=self.nvidia_model,
                    messages=messages,
                    temperature=temperature,
                    response_format=response_format,
                    provider_name="NVIDIA",
                    span=span
                )
            except Exception as e:
                logger.error(f"NVIDIA Build call failed: {e}")
                if span:
                    span.log_retry(2, f"NVIDIA failed: {e}")
                raise e
        else:
            raise ValueError("All LLM providers failed. Ensure either OPENROUTER_API_KEY or NVIDIA_API_KEY is configured.")

    def _call_with_retry(self, client, model, messages, temperature, response_format, provider_name, span=None, max_retries=3):
        delay = 2.0
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"Sending request to {provider_name} using model {model} (Attempt {attempt})...")
                
                kwargs = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature
                }
                
                if response_format:
                    # Some models/providers require JSON object specifier
                    kwargs["response_format"] = response_format
                    
                response = client.chat.completions.create(**kwargs)
                
                # Extract tokens
                usage = getattr(response, "usage", None)
                if usage and span:
                    span.log_token_usage(
                        getattr(usage, "prompt_tokens", 0),
                        getattr(usage, "completion_tokens", 0)
                    )
                
                content = response.choices[0].message.content.strip()
                logger.info(f"Successful response received from {provider_name}.")
                return content
            except Exception as e:
                logger.warning(f"Attempt {attempt} failed on {provider_name}: {e}")
                if span:
                    span.log_retry(attempt, e)
                if attempt == max_retries:
                    raise e
                time.sleep(delay)
                delay *= 2.0
