# CyberSim — Incident Response Playbook Simulator

A local-first, interactive trainer that guides users through decision-making for security incidents using branching scenarios. Each scenario is a decision tree: choices affect containment, impact, compliance, and time scores, and unlock different follow-up situations. End states produce a graded debrief comparing your path to the expert path.

Grounded in the **Cloud Security** and **Cryptography** modules (see `knowledge/`).

## Quick start

```bash
cd /home/living_paradox/cybersim
./run.sh
```

Open **http://127.0.0.1:8123**.

Detached mode:

```bash
./start.sh
./stop.sh
```

Requirements: Python 3.11+, standard library only. No Node, npm, CDN, or network.

## Flow

1. Pick a scenario from the catalog (filter by category/difficulty).
2. Read the situation, evidence, and stakeholders.
3. Choose one of 3 actions. See immediate feedback and score changes.
4. Continue until an outcome node. Review the graded debrief.
5. Compare your path to the expert path; read lessons and runbook.
6. Export the session as Markdown or JSON. Browse past sessions.

## Scenarios (v1)

| Scenario | Category | Difficulty | Nodes |
|---|---|---|---|
| Exposed Cloud Storage Bucket | Cloud Security | Beginner | 7 |
| Cloud Account Hijacking (IAM) | Cloud Security | Intermediate | 6 |
| Ransomware on IaaS Workloads | Cloud Security | Advanced | 8 |
| TLS/Certificate & Crypto Failure | Cryptography | Intermediate | 6 |
| Data Exfiltration via Weak Encryption | Cryptography | Intermediate | 7 |
| DDoS Against Cloud Application | Cloud Security | Beginner | 6 |

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/status` | Health + scenario count |
| GET | `/api/scenarios` | Scenario list |
| GET | `/api/scenarios/{id}` | Full scenario |
| POST | `/api/session/start` | Start session `{scenarioId}` |
| POST | `/api/session/{id}/choose` | Choose `{choiceId}` |
| GET | `/api/session/{id}` | Session state |
| GET | `/api/session/{id}/export.md` | Markdown report |
| GET | `/api/session/{id}/export.json` | JSON report |
| GET | `/api/sessions` | Past sessions |
| DELETE | `/api/session/{id}` | Delete session |

## Knowledge Base

The `knowledge/` folder contains the Cloud Security and Cryptography module texts, rendered in-app under the "Knowledge" tab.

## Tests

```bash
cd /home/living_paradox/cybersim
python3 -m unittest discover -s tests -v
```

## Scope / limits

- Single-user, local only. No auth, no cloud sync.
- Scenarios are editable JSON in `app/scenarios/` — add your own.
- No LLM; all branching and scoring is deterministic.
- No real-time multiplayer or leaderboards.

## License

MIT.
