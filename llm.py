"""
llm.py
Thin wrapper around an LLM call, standing in for the "Einstein LLM" /
Prompt Template layer inside Agentforce.

If an OPENAI_API_KEY environment variable is set, real calls are made
against the OpenAI-compatible chat completions API. Otherwise the
wrapper falls back to a deterministic mock so the whole project runs
out of the box with zero API keys and zero cost -- useful for demos,
interviews, or CI.
"""

import os
import json
import random


class LLMClient:
    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
        self.api_key = os.environ.get("OPENAI_API_KEY")
        self._client = None
        if self.api_key:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=self.api_key)
            except ImportError:
                self._client = None

    @property
    def is_live(self) -> bool:
        return self._client is not None

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
        """Grounded, single-turn completion. Mirrors an Agentforce Prompt
        Template call: system_prompt = instructions + grounded context,
        user_prompt = the specific ask."""
        if self._client:
            response = self._client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return response.choices[0].message.content.strip()
        return self._mock_complete(system_prompt, user_prompt)

    # ------------------------------------------------------------------
    # Mock mode: keeps the project fully runnable without network access
    # or an API key. Produces plausible, varied, template-based output.
    # ------------------------------------------------------------------
    def _mock_complete(self, system_prompt: str, user_prompt: str) -> str:
        if "lead qualification" in system_prompt.lower():
            return self._mock_qualification(user_prompt)
        if "follow-up email" in system_prompt.lower():
            return self._mock_email(user_prompt)
        if "case deflection" in system_prompt.lower():
            return self._mock_case_answer(user_prompt)
        if "opportunity" in system_prompt.lower():
            return self._mock_opportunity_update(user_prompt)
        return "I don't have enough grounded context to answer that confidently."

    def _mock_qualification(self, prompt: str) -> str:
        verdict = random.choice(["Qualified", "Nurture", "Unqualified"])
        reasons = {
            "Qualified": "Budget, authority, need, and timeline are all confirmed.",
            "Nurture": "Need is clear but budget or timeline is not yet confirmed.",
            "Unqualified": "No confirmed budget, authority, or near-term timeline.",
        }
        return json.dumps({
            "verdict": verdict,
            "score": {"Qualified": 85, "Nurture": 55, "Unqualified": 20}[verdict],
            "reasoning": reasons[verdict],
            "next_best_action": (
                "Route to AE for discovery call" if verdict == "Qualified"
                else "Add to nurture cadence" if verdict == "Nurture"
                else "Politely disqualify and log reason"
            ),
        })

    def _mock_email(self, prompt: str) -> str:
        return (
            "Subject: Following up on your recent inquiry\n\n"
            "Hi there,\n\n"
            "Thanks again for your time. Based on what we discussed, I put together "
            "a quick recap of next steps and how our solution maps to what you're "
            "trying to solve.\n\n"
            "Would a 15-minute call later this week work to walk through it?\n\n"
            "Best,\nYour AI Sales Assistant"
        )

    def _mock_case_answer(self, prompt: str) -> str:
        return (
            "Based on our knowledge base, this looks like a common configuration "
            "issue. Try clearing cached settings and re-authenticating; if that "
            "doesn't resolve it, this should be escalated to a specialist."
        )

    def _mock_opportunity_update(self, prompt: str) -> str:
        return json.dumps({
            "recommended_stage": random.choice([
                "Needs Analysis", "Proposal", "Negotiation"
            ]),
            "risk": random.choice(["Low", "Medium", "High"]),
            "recommendation": "No activity in 10+ days -- recommend a check-in call.",
        })
