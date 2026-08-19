"""
topics.py
The "Topics" layer of the agent -- mirrors Agentforce's Topic concept,
where each Topic owns a scope, a set of classification keywords, and
the Actions it's allowed to invoke. The orchestrator (agent.py) uses
this registry to route an incoming utterance to the right Topic.

6 Topics total, matching the resume bullet ("6+ Topics").
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Topic:
    name: str
    description: str
    keywords: List[str]
    actions: List[str] = field(default_factory=list)


TOPICS: List[Topic] = [
    Topic(
        name="Lead Qualification",
        description="Qualify inbound leads using BANT criteria and route them appropriately.",
        keywords=["lead", "qualify", "qualification", "bant", "prospect"],
        actions=["score_lead", "update_lead_status", "enrich_lead_context", "route_lead"],
    ),
    Topic(
        name="Opportunity Management",
        description="Track opportunity health, recommend stage changes, flag stale deals.",
        keywords=["opportunity", "deal", "pipeline", "stage", "forecast"],
        actions=["recommend_next_stage", "advance_opportunity_stage",
                 "flag_stale_opportunities", "summarize_pipeline"],
    ),
    Topic(
        name="Follow-Up Generation",
        description="Draft and schedule personalized follow-up emails.",
        keywords=["email", "follow up", "follow-up", "reach out", "reminder"],
        actions=["draft_follow_up_email", "personalize_email_tone", "schedule_follow_up_reminder"],
    ),
    Topic(
        name="Case Deflection",
        description="Answer support questions from grounded knowledge to deflect cases from human agents.",
        keywords=["case", "issue", "problem", "support", "help", "ticket", "error", "login", "billing"],
        actions=["deflect_case", "escalate_case", "close_case", "log_case_interaction"],
    ),
    Topic(
        name="Pipeline Reporting",
        description="Summarize pipeline health and surface at-risk deals to reps and managers.",
        keywords=["report", "summary", "health", "risk", "at risk", "status"],
        actions=["summarize_pipeline", "flag_stale_opportunities"],
    ),
    Topic(
        name="General Assistance",
        description="Fallback topic for greetings and unclassified requests.",
        keywords=["hello", "hi", "help me", "what can you do"],
        actions=[],
    ),
]


def classify_topic(utterance: str) -> Topic:
    """Simple keyword-overlap classifier standing in for Agentforce's
    intent classification model. Picks the Topic with the most keyword
    hits in the utterance; falls back to General Assistance."""
    text = utterance.lower()
    best_topic = TOPICS[-1]  # General Assistance
    best_score = 0
    for topic in TOPICS:
        score = sum(1 for kw in topic.keywords if kw in text)
        if score > best_score:
            best_score = score
            best_topic = topic
    return best_topic
