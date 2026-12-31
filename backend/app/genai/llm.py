"""Client for any OpenAI-compatible /chat/completions endpoint, including Ollama."""
import json
import urllib.error
import urllib.request

from pydantic import BaseModel, ValidationError


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: int = 90):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.api_key, self.timeout = model, api_key, timeout

    def _post(self, messages: list[dict]) -> str:
        body = {"model": self.model, "messages": messages, "temperature": 0.2,
                "response_format": {"type": "json_object"}}
        headers = {"Content-Type": "application/json", "User-Agent": "BrowseWise/1.0"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc:
            raise LLMError(f"LLM provider returned HTTP {exc.code}.") from exc
        except (OSError, KeyError, IndexError, ValueError) as exc:
            raise LLMError("Could not get a valid response from the LLM provider.") from exc

    def structured(self, system: str, user: str, schema: type[BaseModel]) -> BaseModel:
        """Ask for JSON, validate it, and give the model one chance to repair it."""
        messages = [
            {"role": "system", "content": f"{system}\nReply with JSON matching this schema:\n{json.dumps(schema.model_json_schema())}"},
            {"role": "user", "content": user},
        ]
        for _ in range(2):
            content = self._post(messages) or ""
            try:
                return schema.model_validate_json(content.strip().removeprefix("```json").strip("`\n "))
            except ValidationError as exc:
                messages += [{"role": "assistant", "content": content},
                             {"role": "user", "content": f"That was invalid ({exc.error_count()} errors). Send corrected JSON only."}]
        raise LLMError("The LLM did not return valid structured output.")
