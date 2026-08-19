"""
actions.py
The "Actions" layer of the agent -- discrete, single-purpose functions
an Agentforce Topic would invoke (Apex/Flow actions in the real org).
Each action here is a plain Python function so it can be unit tested
and composed independently of the orchestration layer.

15 actions across the 4 domains below, matching the resume bullet
("15+ Actions") and the 6 Topics defined in topics.py.
"""

import json
from datetime import datetime, timedelta

from models import Lead, LeadStatus, Opportunity, OpportunityStage, Case, CaseStatus
from llm import LLMClient
from knowledge_base import KnowledgeBase


# ---------------------------------------------------------------------
# Lead Qualification actions (Topic: Lead Qualification)
# ---------------------------------------------------------------------

def score_lead(lead: Lead, llm: LLMClient) -> dict:
    """Uses the LLM (BANT-style) to qualify a lead from its captured
    attributes and free-text need."""
    system_prompt = (
        "You are a B2B lead qualification assistant. Perform BANT "
        "(Budget, Authority, Need, Timeline) lead qualification and "
        "respond ONLY as compact JSON with keys: verdict, score, "
        "reasoning, next_best_action."
    )
    user_prompt = (
        f"Lead: {lead.name} at {lead.company}\n"
        f"Budget: {lead.budget}\nAuthority: {lead.authority}\n"
        f"Need: {lead.need}\nTimeline (days): {lead.timeline_days}"
    )
    raw = llm.complete(system_prompt, user_prompt)
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        result = {"verdict": "Nurture", "score": 50, "reasoning": raw, "next_best_action": "Manual review"}
    lead.score = result.get("score", lead.score)
    lead.status = LeadStatus(result.get("verdict", "Nurture")) if result.get("verdict") in LeadStatus._value2member_map_ else LeadStatus.NURTURE
    lead.notes.append(f"Qualification: {result.get('reasoning', '')}")
    return result


def update_lead_status(lead: Lead, status: LeadStatus) -> Lead:
    lead.status = status
    lead.notes.append(f"Status manually set to {status.value}")
    return lead


def enrich_lead_context(lead: Lead) -> str:
    """Placeholder for a CRM/data-enrichment callout (e.g. company
    firmographic lookup). Returns a synthetic enrichment summary."""
    return f"{lead.company} — mid-market company, inferred from domain and lead notes."


def route_lead(lead: Lead) -> str:
    """Deterministic routing rule based on qualification score."""
    if lead.score >= 70:
        return "Routed to Account Executive queue"
    if lead.score >= 40:
        return "Added to nurture email cadence"
    return "Flagged for disqualification review"


# ---------------------------------------------------------------------
# Opportunity Management actions (Topic: Opportunity Management)
# ---------------------------------------------------------------------

def recommend_next_stage(opp: Opportunity, llm: LLMClient) -> dict:
    system_prompt = (
        "You are a sales opportunity assistant. Given the opportunity's "
        "stage, amount, and last activity, recommend the next stage and "
        "flag deal risk. Respond ONLY as compact JSON with keys: "
        "recommended_stage, risk, recommendation."
    )
    user_prompt = (
        f"Opportunity: {opp.name} ({opp.account})\n"
        f"Amount: {opp.amount}\nCurrent stage: {opp.stage.value}\n"
        f"Last activity: {opp.last_activity}"
    )
    raw = llm.complete(system_prompt, user_prompt)
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        result = {"recommended_stage": opp.stage.value, "risk": "Unknown", "recommendation": raw}
    opp.history.append(result)
    return result


def advance_opportunity_stage(opp: Opportunity, new_stage: OpportunityStage) -> Opportunity:
    opp.stage = new_stage
    opp.last_activity = datetime.now().isoformat()
    opp.history.append({"event": "stage_change", "stage": new_stage.value})
    return opp


def flag_stale_opportunities(opportunities: list, days_threshold: int = 10) -> list:
    """Scans for opportunities with no recent activity -- mirrors an
    Agentforce autonomous monitoring action."""
    stale = []
    cutoff = datetime.now() - timedelta(days=days_threshold)
    for opp in opportunities:
        last = datetime.fromisoformat(opp.last_activity)
        if last < cutoff and opp.stage not in (OpportunityStage.CLOSED_WON, OpportunityStage.CLOSED_LOST):
            stale.append(opp)
    return stale


def summarize_pipeline(opportunities: list) -> dict:
    total = sum(o.amount for o in opportunities)
    by_stage = {}
    for o in opportunities:
        by_stage.setdefault(o.stage.value, 0)
        by_stage[o.stage.value] += o.amount
    return {"total_pipeline": total, "by_stage": by_stage, "count": len(opportunities)}


# ---------------------------------------------------------------------
# Follow-Up / Email actions (Topic: Follow-Up Generation)
# ---------------------------------------------------------------------

def draft_follow_up_email(context: str, llm: LLMClient) -> str:
    system_prompt = (
        "You are a sales rep's follow-up email writing assistant. "
        "Write a concise, professional follow-up email based on the "
        "provided context. Include a subject line."
    )
    return llm.complete(system_prompt, context)


def personalize_email_tone(draft: str, tone: str, llm: LLMClient) -> str:
    system_prompt = (
        f"Rewrite the following follow-up email in a {tone} tone, "
        "keeping the same information and subject line."
    )
    return llm.complete(system_prompt, draft)


def schedule_follow_up_reminder(lead_or_opp_id: str, days_from_now: int) -> dict:
    reminder_date = (datetime.now() + timedelta(days=days_from_now)).date().isoformat()
    return {"record_id": lead_or_opp_id, "reminder_date": reminder_date, "status": "scheduled"}


# ---------------------------------------------------------------------
# Case Deflection / Support actions (Topic: Case Deflection)
# ---------------------------------------------------------------------

def deflect_case(case: Case, kb: KnowledgeBase, llm: LLMClient) -> dict:
    """Grounds the LLM response in retrieved knowledge articles before
    answering -- the RAG pattern behind Agentforce's Knowledge grounding."""
    context = kb.as_context(case.description)
    system_prompt = (
        "You are a case deflection assistant performing case deflection. "
        "Answer the customer's issue using ONLY the grounded knowledge "
        "context provided. If the context doesn't cover it, say the case "
        "should be escalated to a human agent."
    )
    user_prompt = f"Customer issue: {case.description}\n\nGrounded knowledge:\n{context}"
    answer = llm.complete(system_prompt, user_prompt)
    deflected = "escalat" not in answer.lower()
    case.status = CaseStatus.DEFLECTED if deflected else CaseStatus.ESCALATED
    case.resolution = answer
    return {"deflected": deflected, "answer": answer, "grounded_on": context}


def escalate_case(case: Case, reason: str) -> Case:
    case.status = CaseStatus.ESCALATED
    case.resolution = f"Escalated to human agent: {reason}"
    return case


def close_case(case: Case, resolution_note: str) -> Case:
    case.status = CaseStatus.CLOSED
    case.resolution = resolution_note
    return case


def log_case_interaction(case: Case, note: str) -> Case:
    case.description += f"\n[log] {note}"
    return case


ACTION_REGISTRY = {
    # Lead Qualification (4)
    "score_lead": score_lead,
    "update_lead_status": update_lead_status,
    "enrich_lead_context": enrich_lead_context,
    "route_lead": route_lead,
    # Opportunity Management (4)
    "recommend_next_stage": recommend_next_stage,
    "advance_opportunity_stage": advance_opportunity_stage,
    "flag_stale_opportunities": flag_stale_opportunities,
    "summarize_pipeline": summarize_pipeline,
    # Follow-Up Generation (3)
    "draft_follow_up_email": draft_follow_up_email,
    "personalize_email_tone": personalize_email_tone,
    "schedule_follow_up_reminder": schedule_follow_up_reminder,
    # Case Deflection (4)
    "deflect_case": deflect_case,
    "escalate_case": escalate_case,
    "close_case": close_case,
    "log_case_interaction": log_case_interaction,
}
