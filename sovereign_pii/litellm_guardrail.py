from typing import Any, Dict, List, Literal, Optional
from .shield import SovereignShield

try:
    from litellm.integrations.custom_guardrail import CustomGuardrail as _LiteLLMBase
    _HAS_LITELLM_BASE = True
except ImportError:
    class _LiteLLMBase:  # type: ignore[no-redef]
        def __init__(self, **kwargs):
            pass

    _HAS_LITELLM_BASE = False


class SovereignPIILiteLLMGuardrail(_LiteLLMBase):
    """
    Native LiteLLM Custom Guardrail for Indian PII Protection & DPDP Compliance.

    Supports BOTH:
      1. LiteLLM Proxy (`config.yaml` via `CustomGuardrail.apply_guardrail`)
      2. Direct LiteLLM Python SDK callbacks (`litellm.callbacks = [...]`)
    """

    def __init__(
        self,
        strategy: str = "TAG",
        allow_list: Optional[List[str]] = None,
        enabled_entities: Optional[List[str]] = None,
        model_path: Optional[str] = None,
        device: Optional[str] = None,
        guardrail_name: str = "sovereign-indian-pii",
        **kwargs
    ):
        if _HAS_LITELLM_BASE:
            super().__init__(guardrail_name=guardrail_name, **kwargs)
        self.guardrail_name = guardrail_name
        self.shield = SovereignShield(
            model_path=model_path,
            strategy=strategy,
            allow_list=allow_list,
            enabled_entities=set(enabled_entities) if enabled_entities is not None else None,
            device=device
        )

    async def apply_guardrail(
        self,
        inputs: Dict[str, Any],
        request_data: Optional[Dict[str, Any]] = None,
        input_type: Literal["request", "response"] = "request",
        logging_obj: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """LiteLLM Proxy unified guardrail entrypoint (redacts texts & structured messages)."""
        if not inputs or not isinstance(inputs, dict):
            return inputs

        if isinstance(inputs.get("texts"), list):
            inputs["texts"] = [
                self.shield.redact(t) if isinstance(t, str) else t
                for t in inputs["texts"]
            ]

        if isinstance(inputs.get("structured_messages"), list):
            for msg in inputs["structured_messages"]:
                if isinstance(msg, dict) and "content" in msg:
                    msg["content"] = self.shield.redact_content(msg["content"])

        return inputs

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
