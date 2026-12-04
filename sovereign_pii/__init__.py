"""
SovereignPII: Sovereign, Air-Gapped Indian PII Defense & Token Gateway.
Built by Rushin Kamani for Indian enterprise DPDP Act 2027 compliance.
"""

from typing import Iterable, Optional
from .shield import SovereignShield, MaskingStrategy
from .litellm_guardrail import SovereignPIILiteLLMGuardrail
from .portkey_guardrail import SovereignPIIPortkeyGuardrail

__version__ = "2.0.0"
__author__ = "Rushin Kamani"
__license__ = "Apache-2.0"

_default_shield: Optional[SovereignShield] = None


def _get_shield(model_path: Optional[str] = None, device: Optional[str] = None) -> SovereignShield:
    global _default_shield
    if model_path is not None or device is not None:
        return SovereignShield(model_path=model_path, device=device)
    if _default_shield is None:
        _default_shield = SovereignShield()
    return _default_shield


def mask(
    text: str,
    strategy: str = "TAG",
    enabled_entities: Optional[Iterable[str]] = None,
    allow_list: Optional[Iterable[str]] = None,
    model_path: Optional[str] = None,
    device: Optional[str] = None
) -> str:
    """
    1-line drop-in function to redact Indian PII.

    Example:
    >>> import sovereign_pii
    >>> clean = sovereign_pii.mask("Mera naam Rahul Sharma hai, Aadhaar 4832 7619 0054")
    >>> print(clean)
    'Mera naam [NAME_MASKED] hai, Aadhaar [AADHAAR_MASKED]'
    """
    shield = _get_shield(model_path=model_path, device=device)
    return shield.redact(
        text,
        strategy=strategy,
        enabled_entities=enabled_entities,
        allow_list=allow_list
    )


def detect(
    text: str,
    enabled_entities: Optional[Iterable[str]] = None,
    allow_list: Optional[Iterable[str]] = None,
    model_path: Optional[str] = None,
    device: Optional[str] = None
):
    """
    1-line drop-in function to detect and locate Indian PII entities with confidence and spans.

    Example:
    >>> import sovereign_pii
    >>> entities = sovereign_pii.detect("Customer Priya Sharma with PAN BKPSN4321R")
    """
    shield = _get_shield(model_path=model_path, device=device)
    return shield.detect(
        text,
        enabled_entities=enabled_entities,
        allow_list=allow_list
    )


__all__ = [
    "SovereignShield",
    "MaskingStrategy",
    "SovereignPIILiteLLMGuardrail",
    "SovereignPIIPortkeyGuardrail",
    "mask",
    "detect"
]
