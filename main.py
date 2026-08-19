"""
main.py
End-to-end demo of the AI Sales Assistant. Runs with zero setup
(mock LLM mode) or with a real OpenAI key set as OPENAI_API_KEY.

Run: python main.py
"""

from datetime import datetime, timedelta

from agent import SalesAssistantAgent
from models import Lead, Opportunity, Case, OpportunityStage


def line():
    print("-" * 70)


def main():
    agent = SalesAssistantAgent(kb_directory="sample_knowledge")
    print(f"LLM mode: {'LIVE (OpenAI)' if agent.llm.is_live else 'MOCK (no API key set)'}")
    line()

    # --- 1. Lead Qualification -----------------------------------------
    lead = Lead(
        id="L-001", name="Jordan Lee", company="Acme Robotics",
        email="jordan@acmerobotics.com", budget=50000, authority=True,
        need="Need to automate outbound SDR follow-ups", timeline_days=30,
    )
    agent.add_lead(lead)
    print("TOPIC: Lead Qualification")
    result = agent.handle("Can you qualify this new lead?", record_id="L-001")
    print(result["output"])
    line()

    # --- 2. Opportunity Management --------------------------------------
    opp = Opportunity(
        id="O-001", name="Acme Robotics - Platform License", account="Acme Robotics",
        amount=120000, stage=OpportunityStage.NEEDS_ANALYSIS,
        last_activity=(datetime.now() - timedelta(days=14)).isoformat(),
    )
    agent.add_opportunity(opp)
    print("TOPIC: Opportunity Management")
    result = agent.handle("What's the status on this opportunity?", record_id="O-001")
    print(result["output"])
    line()

    # --- 3. Follow-Up Generation -----------------------------------------
    print("TOPIC: Follow-Up Generation")
    result = agent.handle(
        "Draft a follow-up email to Jordan Lee after our discovery call "
        "about automating SDR follow-ups, budget is approved at $50k."
    )
    print(result["output"])
    line()

    # --- 4. Case Deflection (grounded in knowledge_base) -----------------
    case = Case(
        id="C-001", subject="Can't log in",
        description="Customer says they cannot log in after resetting their password.",
        account="Acme Robotics",
    )
    agent.add_case(case)
    print("TOPIC: Case Deflection")
    result = agent.handle("I have a support issue, I can't log in", record_id="C-001")
    print("Deflected:", result["output"]["deflected"])
    print("Answer:", result["output"]["answer"])
    line()

    # --- 5. Pipeline Reporting --------------------------------------------
    print("TOPIC: Pipeline Reporting")
    result = agent.handle("Give me a pipeline health report")
    print(result["output"])
    line()

    # --- 6. General Assistance (fallback topic) ---------------------------
    print("TOPIC: General Assistance")
    result = agent.handle("Hi, what can you do?")
    print(result["output"])
    line()


if __name__ == "__main__":
    main()
