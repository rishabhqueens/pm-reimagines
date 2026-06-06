# Docebo — TAM Pre-Call Intelligence

**Live demo:** https://tam-vercel.vercel.app

A tool for a Docebo **Technical Account Manager (TAM)** to run a fast, call-ready health analysis on an
assigned account before a client call — pick the TAM, pick the account, and in ~30 seconds get a
benchmarked briefing (and an optional email snapshot).

---

## ⚙️ This is an n8n + AI-agent project — not a front-end reimagination

> Unlike the other entries in this portfolio (which reimagine a product's UI), **this one is primarily a
> workflow-automation + AI project.** The web page is just the **trigger and the report viewer**. The
> substance lives in an **n8n workflow** that scrapes account data across APIs, computes metrics with
> documented formulas, benchmarks them, and wraps **OpenAI GPT‑4o** to synthesise everything into a
> structured briefing. If you only look at one thing, look at [`n8n/`](./n8n).

---

## Problem / Approach / Outcome

**Problem.** Before a client call, a TAM scrambles across dashboards (LMS usage, enrolments, API health,
support tickets) to piece together how an account is *actually* doing. It's slow, manual, and easy to walk
in under-prepared.

**Approach.** Move the prep into an automation. A lightweight web form collects the TAM's selections and
hands off to an n8n workflow that does the data pull, the math, the benchmarking, and an AI synthesis —
then returns a single, structured briefing. The numbers are computed deterministically in code (with a
visible "provenance" formula for each); the AI only writes the *narrative*, so figures are never
hallucinated.

**Outcome.** A deployed, working pipeline: form → webhook → metrics → GPT‑4o → tabbed report + email. The
report opens with a 5-bullet plain-English summary and drills into account details, a "Race towards
Objectives" view, an engagement **radar vs company benchmark**, and per-objective **provenance / benchmark /
probe** cards.

---

## How it works

```mermaid
flowchart LR
  A[Web form on Vercel] -->|POST JSON| B[n8n Webhook]
  B --> C[Parse &amp; structure payload]
  C --> D[B1 · Fetch + compute 10 metrics<br/>users / enrolments / API logs / tickets]
  D --> E[B2 · Threshold red-alerts]
  E --> F[B3 · GPT‑4o: support-ticket sentiment]
  F --> G[B4 · Positive wins]
  G --> H[Merge all branches]
  H --> I[Build objective scorecard<br/>+ benchmarks + engagement radar + account details]
  I --> J[GPT‑4o synthesis → structured JSON]
  J --> K[Respond to Webhook → dashboard]
  J --> L{Email provided?}
  L -->|yes| M[Build HTML report → Gmail]
```

1. **Trigger.** The static page (`web/`) POSTs the TAM's selections (account, objectives, thresholds,
   optional email) to an n8n **webhook**.
2. **Scrape + compute.** The workflow pulls the account's (mock) Docebo + support data and computes **10
   engagement metrics**, each with a one-line **provenance** string (e.g. `43 active ÷ 80 seats = 54%`).
3. **Benchmark.** Every selected objective is scored against its target and against **two references** — the
   TAM's assigned-accounts average and the overall company average.
4. **AI wrapper (two GPT‑4o calls).** One scores **support-ticket sentiment**; a second takes the
   deterministic scorecard as ground truth and returns **structured JSON** (account health, per-objective
   talking points + probe questions, exec summary). Code owns the numbers; the model owns the words.
5. **Deliver.** The workflow responds to the webhook with the full JSON (the page renders the tabbed
   report) and, if an email was given, sends an HTML snapshot via Gmail.

## The report

- **Summary** — 5 auto-generated bullets (health tag, objectives behind, what's going well, support
  sentiment, where to focus).
- **Account details** — rep, plan, seats, billing/MRR, contract period.
- **Race towards Objectives** — progress bars vs target.
- **Engagement radar** — account vs company benchmark across 6 engagement axes (Chart.js).
- **Objectives deep-dive** — per metric: actual vs target, both benchmarks, **provenance** (how it was
  calculated) and **probe** (questions to ask on the call).
- **Risks &amp; support** — red flags + AI-scored support sentiment + wins.

---

## Tech

| Layer | Choice |
|---|---|
| Orchestration | **n8n** (self-hosted) — webhook-triggered workflow, 18 nodes |
| AI | **OpenAI GPT‑4o** — support sentiment + structured synthesis (JSON-constrained) |
| Data | **mockapi.io** endpoints mirroring Docebo's shape (users, enrolments, api-logs, tickets) |
| Front end | Static HTML/CSS/JS, **Chart.js** radar, **Inter** + Docebo brand colours |
| Hosting | **Vercel** (web) · n8n on a VPS behind Caddy |

## Repo contents

```
docebo-tam-precall/
├─ web/                      # the trigger + report viewer (deployed to Vercel)
│  ├─ index.html
│  ├─ vercel.json
│  └─ assets/
└─ n8n/
   ├─ tam-precall-v2.workflow.json   # importable n8n workflow (OpenAI key redacted)
   ├─ build_workflow.py              # generator that emits the workflow JSON
   └─ seed_mock.mjs                  # seeds richer mock data into mockapi
```

## Run it yourself

1. **n8n:** import `n8n/tam-precall-v2.workflow.json`. Replace `YOUR_OPENAI_API_KEY` (in the two GPT‑4o
   Code nodes) with your key — or, better, set it via an n8n credential / env var. Connect a Gmail
   credential on the email node (optional). Publish the workflow.
2. **Web:** deploy `web/` to Vercel (or open `index.html` locally) and point `WEBHOOK_URL` in `index.html`
   at your n8n webhook.
3. *(optional)* `node n8n/seed_mock.mjs` to load richer demo data into the mock API.

> Note: the committed workflow has the OpenAI key **redacted** (`YOUR_OPENAI_API_KEY`). Never commit a real
> key — use an n8n credential or environment variable.

---

*Unaffiliated personal project. See the repository [DISCLAIMER](../DISCLAIMER.md). Docebo and its marks are
the property of Docebo Inc.*
