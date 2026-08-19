"""
agent.py
Top-level orchestrator: the Python equivalent of an Agentforce Agent
Builder configuration. Owns:
  - Topics (intent scopes)
  - Actions (callable capabilities)
  - Context Variables (session state carried across turns)
  - Prompt Templates (system prompts baked into llm.py / actions.py)
  - Knowledge grounding (knowledge_base.py)

This is intentionally a "hybrid approach" like the resume bullet
describes: deterministic routing/rules where precision matters
(status transitions, stale-deal thresholds) plus LLM reasoning where
judgment is needed (qualification, email tone, case answers).
"""

import os
import uuid

from topics import classify_topic
from llm import LLMClient
from knowledge_base import KnowledgeBase
from models import Lead, Opportunity, Case, LeadStatus, OpportunityStage, CaseStatus
import actions


class SalesAssistantAgent:
    def __init__(self, kb_directory: str = "sample_knowledge"):
        self.llm = LLMClient()
        self.kb = KnowledgeBase(kb_directory)
        # Context Variables: session-scoped state, mirroring Agentforce's
        # Context Variable concept (carried across turns in a session).
        self.context = {
            "session_id": str(uuid.uuid4()),
            "leads": {},
            "opportunities": {},
            "cases": {},
            "turn_count": 0,
        }

    # ------------------------------------------------------------------
    # Record management (would be SOQL/DML against Salesforce objects)
    # ------------------------------------------------------------------
    def add_lead(self, lead: Lead):
        self.context["leads"][lead.id] = lead

    def add_opportunity(self, opp: Opportunity):
        self.context["opportunities"][opp.id] = opp

    def add_case(self, case: Case):
        self.context["cases"][case.id] = case

    # ------------------------------------------------------------------
    # Main entry point: one conversational turn
    # ------------------------------------------------------------------
    def handle(self, utterance: str, record_id: str = None) -> dict:
        self.context["turn_count"] += 1
        topic = classify_topic(utterance)
        result = {"topic": topic.name, "utterance": utterance, "output": None}

        if topic.name == "Lead Qualification" and record_id:
            lead = self.context["leads"].get(record_id)
            if lead:
                qualification = actions.score_lead(lead, self.llm)
                routing = actions.route_lead(lead)
                result["output"] = {"qualification": qualification, "routing": routing}

        elif topic.name == "Opportunity Management" and record_id:
            opp = self.context["opportunities"].get(record_id)
            if opp:
                result["output"] = actions.recommend_next_stage(opp, self.llm)

        elif topic.name == "Follow-Up Generation":
            result["output"] = actions.draft_follow_up_email(utterance, self.llm)

        elif topic.name == "Case Deflection" and record_id:
            case = self.context["cases"].get(record_id)
            if case:
                result["output"] = actions.deflect_case(case, self.kb, self.llm)

        elif topic.name == "Pipeline Reporting":
            opps = list(self.context["opportunities"].values())
            result["output"] = {
                "summary": actions.summarize_pipeline(opps),
                "stale": [o.id for o in actions.flag_stale_opportunities(opps)],
            }

        else:
            result["output"] = (
                "Hi! I can qualify leads, manage opportunities, draft "
                "follow-up emails, deflect support cases, and report on "
                "pipeline health. What would you like help with?"
            )

        return result
