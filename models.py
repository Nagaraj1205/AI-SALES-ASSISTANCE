"""
models.py
Core data structures for the AI Sales Assistant.

These mirror the kind of records an Agentforce agent would read/write
in Salesforce (Lead, Opportunity, Case) but as plain Python dataclasses
so the whole project can run standalone, with no CRM required.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class LeadStatus(str, Enum):
    NEW = "New"
    WORKING = "Working"
    QUALIFIED = "Qualified"
    UNQUALIFIED = "Unqualified"
    NURTURE = "Nurture"


class OpportunityStage(str, Enum):
    PROSPECTING = "Prospecting"
    QUALIFICATION = "Qualification"
    NEEDS_ANALYSIS = "Needs Analysis"
    PROPOSAL = "Proposal"
    NEGOTIATION = "Negotiation"
    CLOSED_WON = "Closed Won"
    CLOSED_LOST = "Closed Lost"


class CaseStatus(str, Enum):
    NEW = "New"
    IN_PROGRESS = "In Progress"
    DEFLECTED = "Deflected"
    ESCALATED = "Escalated"
    CLOSED = "Closed"


@dataclass
class Lead:
    id: str
    name: str
    company: str
    email: str
    budget: Optional[float] = None
    authority: bool = False
    need: str = ""
    timeline_days: Optional[int] = None
    status: LeadStatus = LeadStatus.NEW
    score: int = 0
    notes: list = field(default_factory=list)


@dataclass
class Opportunity:
    id: str
    name: str
    account: str
    amount: float
    stage: OpportunityStage = OpportunityStage.PROSPECTING
    close_date: Optional[str] = None
    last_activity: str = field(default_factory=lambda: datetime.now().isoformat())
    history: list = field(default_factory=list)


@dataclass
class Case:
    id: str
    subject: str
    description: str
    account: str
    status: CaseStatus = CaseStatus.NEW
    resolution: Optional[str] = None
