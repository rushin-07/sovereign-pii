"""
Production-Grade Air-Gapped FastAPI Server & Portkey Webhook Guardrail for SovereignPII v2.

Endpoints:
- GET  /health            : Liveness check
- POST /detect-pii        : Extract & redact Indian PII entities with character spans
- POST /portkey-webhook   : Native Portkey BYOG Webhook endpoint (returns verdict + transformedData)
"""

import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from fastapi import FastAPI
import uvicorn

from sovereign_pii import SovereignShield, MaskingStrategy

app = FastAPI(
    title="SovereignPII v2 Defense API",
    description="Air-Gapped Indian PII Detection, Redaction & Portkey Webhook Gateway",
    version="2.0.1"
)

_shield: Optional[SovereignShield] = None


def get_shield() -> SovereignShield:
    global _shield
    if _shield is None:
        _shield = SovereignShield()
    return _shield


class PIISpan(BaseModel):
    label: str
    text: str
    start: int
    end: int
    confidence: float
    source: str


class PIIRequest(BaseModel):
    text: str
    strategy: str = "TAG"
    allow_list: Optional[List[str]] = None
    enabled_entities: Optional[List[str]] = None


class PIIResponse(BaseModel):
    entities: List[PIISpan]
    masked_text: str
    latency_ms: float


@app.get("/health")
def health():
    shield = get_shield()
    return {
        "status": "healthy",
        "device": "cuda" if shield.device == 0 else "cpu",
        "model": shield.model_path,
        "version": "2.0.1"
    }


@app.post("/detect-pii", response_model=PIIResponse)
def detect_pii(req: PIIRequest):
    t0 = time.perf_counter()
    shield = get_shield()
    entities = shield.detect(
        req.text,
        enabled_entities=req.enabled_entities,
        allow_list=req.allow_list
    )
    masked = shield.redact_entities(req.text, entities, strategy=req.strategy)
    spans = [
        PIISpan(
            label=e["label"],
            text=e["word"],
            start=e["start"],
            end=e["end"],
            confidence=round(float(e.get("score", 1.0)), 4),
            source=str(e.get("source", "hybrid"))
        )
        for e in entities
    ]
    return PIIResponse(
        entities=spans,
        masked_text=masked,
        latency_ms=round((time.perf_counter() - t0) * 1000, 2)
    )


@app.post("/portkey-webhook")
def portkey_webhook(payload: Dict[str, Any]):
    """
    Compatible with Portkey AI Gateway Bring-Your-Own-Guardrail (Webhook) spec.
    Sanitizes request or response JSON/text and returns verdict=True with transformedData.
    """
    shield = get_shield()
    hook_type = payload.get("hookType", "beforeRequestHook")
    transformed: Dict[str, Any] = {}

    if "request" in payload and isinstance(payload["request"], dict):
        req_block = payload["request"]
        req_out: Dict[str, Any] = {}
        if isinstance(req_block.get("text"), str):
            req_out["text"] = shield.redact(req_block["text"])
        if isinstance(req_block.get("json"), dict):
            req_json = req_block["json"].copy()
            if isinstance(req_json.get("messages"), list):
                req_json["messages"] = [
                    {**m, "content": shield.redact_content(m["content"])}
                    if isinstance(m, dict) and "content" in m else m
                    for m in req_json["messages"]
                ]
            if isinstance(req_json.get("prompt"), str):
                req_json["prompt"] = shield.redact(req_json["prompt"])
            req_out["json"] = req_json
        if req_out:
            transformed["request"] = req_out

    if "response" in payload and isinstance(payload["response"], dict):
        resp_block = payload["response"]
        resp_out: Dict[str, Any] = {}
        if isinstance(resp_block.get("text"), str):
            resp_out["text"] = shield.redact(resp_block["text"])
        if isinstance(resp_block.get("json"), dict):
            resp_json = resp_block["json"].copy()
            if isinstance(resp_json.get("choices"), list):
                new_choices = []
                for ch in resp_json["choices"]:
                    if isinstance(ch, dict) and isinstance(ch.get("message"), dict) and "content" in ch["message"]:
                        ch_copy = ch.copy()
                        ch_copy["message"] = {
                            **ch["message"],
                            "content": shield.redact_content(ch["message"]["content"])
                        }
                        new_choices.append(ch_copy)
                    else:
                        new_choices.append(ch)
                resp_json["choices"] = new_choices
            resp_out["json"] = resp_json
        if resp_out:
            transformed["response"] = resp_out

    # Direct flat text payload fallback
    if not transformed and isinstance(payload.get("text"), str):
        key = "response" if "after" in str(hook_type).lower() else "request"
        transformed[key] = {"text": shield.redact(payload["text"])}

    return {"verdict": True, "transformedData": transformed}


if __name__ == "__main__":
    print("Starting SovereignPII v2 API & Portkey Webhook on http://127.0.0.1:8000...")
    uvicorn.run(app, host="127.0.0.1", port=8000)
