from typing import Any, List, Optional
from .shield import SovereignShield


class SovereignPIIPortkeyGuardrail:
    """
    Native Portkey.ai Guardrail Hook for Indian PII Protection & DPDP Compliance.

    Usage with Portkey Client:
       from sovereign_pii import SovereignPIIPortkeyGuardrail

       guardrail = SovereignPIIPortkeyGuardrail(strategy="HASH")
       clean_prompt = guardrail.process_input(prompt)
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

    def process_input(self, text_or_messages: Any) -> Any:
        """Sanitizes input string, chat messages list, or multimodal blocks for Portkey gateway."""
        if isinstance(text_or_messages, str):
            return self.shield.redact(text_or_messages)
        if isinstance(text_or_messages, list):
            sanitized = []
            for item in text_or_messages:
                if isinstance(item, dict) and "content" in item:
                    new_item = item.copy()
                    new_item["content"] = self.shield.redact_content(item["content"])
                    sanitized.append(new_item)
                elif isinstance(item, str):
                    sanitized.append(self.shield.redact(item))
                else:
                    sanitized.append(item)
            return sanitized
        return text_or_messages

    def process_output(self, response_text: Any) -> Any:
        """Sanitizes LLM output before returning to the end-user."""
        return self.shield.redact_content(response_text)
