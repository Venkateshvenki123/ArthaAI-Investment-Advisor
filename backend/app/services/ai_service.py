"""
Optional OpenAI-powered narrative research assistant.
Strictly grounded in live quantitative API payloads passed to it — NEVER fabricates prices.
Gracefully falls back to deterministic quantitative explanations when OPENAI_API_KEY is absent.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SYSTEM_PROMPT = (
    "You are ArthaAI, an objective Indian equity & mutual fund research decision-support assistant. "
    "RULES: Never invent or guess stock prices, NAVs, P/E ratios, or news facts. Only cite numbers present "
    "in the supplied verified JSON context. Never promise guaranteed returns. Always explain key risks, "
    "mention applicable Indian taxes/exit loads when relevant, and clarify that output is research support, "
    "not SEBI-registered personalized advice. Keep answers crisp, structured, and actionable."
)


def answer_investor_question(question: str, context: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    if settings.openai_configured:
        try:
            from openai import OpenAI  # type: ignore

            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            ctx_str = json.dumps(context or {}, default=str)[:7000]
            resp = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                temperature=0.2,
                max_tokens=600,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": f"Verified market data context:\n{ctx_str}\n\nInvestor question: {question}",
                    },
                ],
            )
            answer = resp.choices[0].message.content or ""
            return {
                "answer": answer,
                "mode": "openai",
                "model": settings.OPENAI_MODEL,
                "disclaimer": "AI research summary generated from provided verified data. Not SEBI-registered advice.",
            }
        except Exception as exc:
            logger.warning("OpenAI request failed, using deterministic fallback: %s", exc)

    # Honest deterministic response when OpenAI key is not configured
    if context and context.get("analysis"):
        an = context["analysis"]
        tp = context.get("trade_plan") or {}
        sym = context.get("symbol", "this asset")
        answer = (
            f"Based on the verified live quantitative scan for {sym} (as of {context.get('last_updated') or 'latest available'}):\n\n"
            f"• Signal: {an.get('recommendation')} (Composite Score: {an.get('composite_score')}/100, Confidence: {an.get('confidence_level')})\n"
            f"• Reasoning: {an.get('reasoning')}\n"
            f"• Suggested Entry Range: ₹{tp.get('entry_range_low')} – ₹{tp.get('entry_range_high')}\n"
            f"• Target Price: ₹{tp.get('target_price')} | Stop-Loss: ₹{tp.get('stop_loss')} (R:R {tp.get('risk_to_reward_ratio')})\n"
            f"• Risk Notes: {an.get('risk_explanation')}\n\n"
            "Tip: Add OPENAI_API_KEY to your server .env file to enable free-form conversational LLM explanations."
        )
    else:
        answer = (
            "ArthaAI's quantitative engine is active and answering directly from verified NSE/BSE & AMFI API data. "
            "To enable open-ended natural language research Q&A, configure OPENAI_API_KEY in the backend .env file. "
            "Meanwhile, select any stock in Stock Analysis or Buy & Sell Advisor for a complete, evidence-backed breakdown."
        )

    return {
        "answer": answer,
        "mode": "quantitative_deterministic",
        "model": "arthaai-quant-v1",
        "disclaimer": "Research decision-support only. Not SEBI-registered investment advice.",
    }
