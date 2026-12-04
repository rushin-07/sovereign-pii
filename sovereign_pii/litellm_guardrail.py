from typing import Any, Dict, List, Optional
from .shield import SovereignShield


class SovereignPIILiteLLMGuardrail:
    """
    Native LiteLLM Custom Guardrail for Indian PII Protection & DPDP Compliance.

    Usage in LiteLLM:
       import litellm
       from sovereign_pii import SovereignPIILiteLLMGuardrail

       litellm.input_callbacks = [SovereignPIILiteLLMGuardrail(strategy="TAG")]
    """

    def __init__(
        self,
        strategy: str = "TAG",
        allow_list: Optional[List[str]] = None,
        enabled_entities: Optional[List[str]] = None,
        model_path: Optional[str] = None,
        device: Optional[str] = None
    ):
        self.shield = SovereignShield(
            model_path=model_path,
            strategy=strategy,
            allow_list=allow_list,
            enabled_entities=set(enabled_entities) if enabled_entities is not None else None,
            device=device
        )

    async def async_pre_call_hook(
        self,
        user_api_key_dict: Optional[Dict[str, Any]] = None,
        cache: Optional[Any] = None,
        data: Optional[Dict[str, Any]] = None,
        call_type: str = "completion"
    ) -> Optional[Dict[str, Any]]:
        """Asynchronously intercepts LiteLLM payload before forwarding to LLM provider."""
        return self._sanitize_payload(data)

    def pre_call_hook(
        self,
        user_api_key_dict: Optional[Dict[str, Any]] = None,
        cache: Optional[Any] = None,
        data: Optional[Dict[str, Any]] = None,
        call_type: str = "completion"
    ) -> Optional[Dict[str, Any]]:
        """Synchronously intercepts LiteLLM payload before forwarding to LLM provider."""
        return self._sanitize_payload(data)

    def _sanitize_payload(self, data: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not data or not isinstance(data, dict):
            return data

        if "messages" in data and isinstance(data["messages"], list):
            for msg in data["messages"]:
                if isinstance(msg, dict) and "content" in msg:
                    msg["content"] = self.shield.redact_content(msg["content"])

        for field in ("prompt", "input"):
            if field in data:
                if isinstance(data[field], str):
                    data[field] = self.shield.redact(data[field])
                elif isinstance(data[field], list):
                    data[field] = [
                        self.shield.redact(p) if isinstance(p, str) else p
                        for p in data[field]
                    ]

        return data
