from __future__ import annotations

import json
from datetime import datetime, timedelta

from flask import Flask, jsonify, render_template, request

from agent import SalesAssistantAgent
from models import Case, Lead, Opportunity, OpportunityStage

app = Flask(__name__)
_agent = None


def seed_demo_data(agent: SalesAssistantAgent):
    lead = Lead(
        id="L-001",
        name="Jordan Lee",
        company="Acme Robotics",
        email="jordan@acmerobotics.com",
        budget=50000,
        authority=True,
        need="Need to automate outbound SDR follow-ups",
        timeline_days=30,
    )
    agent.add_lead(lead)

    opportunity = Opportunity(
        id="O-001",
        name="Acme Robotics - Platform License",
        account="Acme Robotics",
        amount=120000,
        stage=OpportunityStage.NEEDS_ANALYSIS,
        last_activity=(datetime.now() - timedelta(days=14)).isoformat(),
    )
    agent.add_opportunity(opportunity)

    case = Case(
        id="C-001",
        subject="Can't log in",
        description="Customer says they cannot log in after resetting their password.",
        account="Acme Robotics",
    )
    agent.add_case(case)

    return {"lead": lead, "opportunity": opportunity, "case": case}


def get_agent() -> SalesAssistantAgent:
    global _agent
    if _agent is None:
        _agent = SalesAssistantAgent(kb_directory="sample_knowledge")
        seed_demo_data(_agent)
    return _agent


def detect_record_id(text: str) -> str | None:
    lowered = text.lower()

    if any(term in lowered for term in ["lead", "jordan", "qualify", "budget", "bant"]):
        return "L-001"
    if any(term in lowered for term in ["opportunity", "deal", "pipeline", "stage", "forecast"]):
        return "O-001"
    if any(term in lowered for term in ["case", "support", "login", "issue", "error", "can't log in"]):
        return "C-001"
    return None


def format_output(output):
    if isinstance(output, dict):
        if "deflected" in output and "answer" in output:
            return f"Deflected: {output['deflected']}\nAnswer: {output['answer']}"

        if "qualification" in output:
            qualification = output["qualification"]
            lines = [
                f"Qualification: {qualification.get('verdict', 'Unknown')}",
                f"Score: {qualification.get('score', 'n/a')}",
                f"Reasoning: {qualification.get('reasoning', '')}",
                f"Next best action: {qualification.get('next_best_action', '')}",
                f"Routing: {output.get('routing', '')}",
            ]
            return "\n".join(lines)

        return json.dumps(output, indent=2)

    return str(output)


@app.route("/")
def index():
    agent = get_agent()
    mode = "LIVE (OpenAI)" if agent.llm.is_live else "MOCK (no API key set)"
    return render_template("index.html", llm_mode=mode)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Please enter a prompt."}), 400

    agent = get_agent()
    record_id = detect_record_id(message)
    result = agent.handle(message, record_id=record_id)

    response = format_output(result["output"])
    return jsonify({
        "topic": result.get("topic"),
        "response": response,
        "mode": "LIVE (OpenAI)" if agent.llm.is_live else "MOCK (no API key set)",
    })


@app.route("/api/demo", methods=["POST"])
def api_demo():
    agent = get_agent()
    prompts = [
        ("Can you qualify this new lead?", "L-001"),
        ("What's the status on this opportunity?", "O-001"),
        ("Draft a follow-up email to Jordan Lee after our discovery call about automating SDR follow-ups, budget is approved at $50k.", None),
        ("I have a support issue, I can't log in", "C-001"),
        ("Give me a pipeline health report", None),
        ("Hi, what can you do?", None),
    ]

    results = []
    for prompt, record_id in prompts:
        result = agent.handle(prompt, record_id=record_id)
        results.append({
            "prompt": prompt,
            "topic": result.get("topic"),
            "response": format_output(result["output"]),
        })

    return jsonify({"results": results})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
