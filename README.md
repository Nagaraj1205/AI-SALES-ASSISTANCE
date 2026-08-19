# AI Sales Assistant (Python port of the Agentforce project)

A standalone Python re-implementation of an Agentforce-style autonomous
AI Sales Assistant. It reproduces the same architecture Salesforce
Agentforce uses -- **Topics**, **Actions**, **Context Variables**,
**Prompt Templates**, and **Knowledge grounding** -- as plain Python so
it can run anywhere, with or without an LLM API key.

## Architecture

| Agentforce concept | Python equivalent |
|---|---|
| Topics | `topics.py` -- 6 topics with keyword-based intent classification |
| Actions | `actions.py` -- 15 discrete, independently testable functions |
| Context Variables | `agent.py` -- session dict carried across turns |
| Prompt Templates | System prompts embedded in `actions.py` / `llm.py` |
| Knowledge grounding | `knowledge_base.py` -- retrieval over `sample_knowledge/*.txt` |
| Einstein LLM | `llm.py` -- OpenAI-compatible client with a deterministic mock fallback |

### Topics (6)
1. **Lead Qualification** -- BANT scoring, routing
2. **Opportunity Management** -- stage recommendations, stale-deal detection
3. **Follow-Up Generation** -- email drafting and tone personalization
4. **Case Deflection** -- RAG-style answers grounded in knowledge articles
5. **Pipeline Reporting** -- pipeline summaries and risk flags
6. **General Assistance** -- fallback topic

### Actions (15)
`score_lead`, `update_lead_status`, `enrich_lead_context`, `route_lead`,
`recommend_next_stage`, `advance_opportunity_stage`,
`flag_stale_opportunities`, `summarize_pipeline`,
`draft_follow_up_email`, `personalize_email_tone`,
`schedule_follow_up_reminder`, `deflect_case`, `escalate_case`,
`close_case`, `log_case_interaction`

## Running it

No dependencies are required to try it out -- the LLM layer falls back
to a deterministic mock when no API key is present:

```bash
python main.py
```

To use a real LLM instead of the mock:

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
python main.py
```

## Project layout

```
ai_sales_assistant/
├── agent.py              # Orchestrator: routes turns to topics/actions
├── topics.py              # Topic definitions + intent classifier
├── actions.py              # 15 callable actions
├── llm.py                  # LLM client (live + mock fallback)
├── knowledge_base.py       # Knowledge-article grounding (RAG-lite)
├── models.py                # Lead / Opportunity / Case dataclasses
├── main.py                   # End-to-end demo covering every topic
├── sample_knowledge/          # Sample knowledge articles for case deflection
└── requirements.txt
```

## Extending

- Swap `knowledge_base.py`'s keyword retrieval for a real embeddings
  index (e.g. FAISS, pgvector) to scale grounding.
- Swap `models.py`'s in-memory dicts for a real DB or CRM API to
  persist leads/opportunities/cases.
- Add new Topics/Actions by extending `topics.py` and `actions.py` --
  the orchestrator in `agent.py` doesn't need to change.
