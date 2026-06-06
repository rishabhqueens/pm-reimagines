# PM Re-imagines 

My take as a seasoned *product manager* on some market-known companies or products. All of these were built as working demos as part of some job application to the firms. None of the projects represent or should be seen as the real brand voice or product voice.

Each entry below is a real product I admire, picked up from the outside, and re-imagined as a working prototype. 

The goal is to demonstrate: 
1. Product intuition 
2. Workflow design
3. Platform strategy
4. AI-native PM thinking

Most prototypes are intentionally lightweight.

If you're a recruiter or hiring manager, the live demos are the artifact. The repos behind each one carry a short analysis in foramat: **Problem / Approach / Outcome** along with the features I built.

# How These Projects Are Built

Every project follows roughly the same process:

1. Experience the actual product and workflows firsthand  
2. Study onboarding flows, edge cases, reviews, demos, docs, and competitor patterns  
3. Use social listening, real product demos, and user pain points to identify friction/opportunity areas  
4. Design workflows and wireframes rapidly using AI-assisted ideation  
5. Write detailed Claude markdown specs  
   *(problem → users → workflows → guardrails → UX states)*  
6. Build interactive prototypes through rapid “vibe-coding”
7. Deploy on vercel for public access

---



# The Portfolio

| # | Company/Product Name | Industry | Prototype Focus Area | Live | Source |
|---|---|---|---|---|---|
| 1 | **Felix** | Healthcare | New Onboarding Experience + Acquisition/Conversion improvement | [Live ↗](https://rishabh-felix-demo.vercel.app) | [Repo](https://github.com/rishabhqueens/felix-telehealth-demo) |
| 2 | **Jane** | EHR / Healthcare | Clinic engagement features + Embedded staff training | [Live ↗](https://jane-demo-rishi.vercel.app) | [Repo](https://github.com/rishabhqueens/jane-demo-rishi) |
| 3 | **Benevity** | Non-Profits / ESG | Grants application screening layer | [Live ↗](https://benevity-rishabh-demo.vercel.app) | [Repo](https://github.com/rishabhqueens/benevity-grants-demo) |
| 4 | **Relay** | Fintech / Business Banking | Auto-transfer Automation + Engagement features | [Live ↗](https://rishabh-relay-demo.vercel.app/home) | [Repo](https://github.com/rishabhqueens/relay-banking-demo) |
| 5 | **Moneris** | Fintech / Payments | New Developer portal targeting conversion and onboarding | [Live ↗](https://rishabh-moneris-portal.vercel.app) | [Repo](https://github.com/rishabhqueens/moneris-developer-portal-demo) |
| 6 | **NPX** | Nuclear / Energy | New scenario based forecasting intelligence layer | [Live ↗](https://rishabh-npx-ai.vercel.app) | [Repo](https://github.com/rishabhqueens/npx-scenario-studio-demo) |
| 7 | **Jobber** | Services / CRM | Advanced invoicing features | [Live ↗](https://jobber-demo-six.vercel.app) | [Repo](https://github.com/rishabhqueens/jobber-demo) |
| 8 | **Docebo (365Talents)** | Talent / L&D | AI Skills Mapping and Smart Project Placement features | [Live ↗](https://rishabh-skills-demo.vercel.app) | [Repo](https://github.com/rishabhqueens/365talents-skills-demo) |
| 9 | **Spare** | Transit | AI case triage tuned to transit operations | [Live ↗](https://spare-resolve-rishabh.vercel.app) | [Repo](https://github.com/rishabhqueens/spare-resolve-demo) |
| 10 | **Ada** | CX Automation | Playbook Test Lab to A/B test automation flows | [Live ↗](https://rishabh-ada-platform.vercel.app) | [Repo](https://github.com/rishabhqueens/ada-platform-demo) |
| 11 | **Priceline** | Travel | Confidence-driven booking (Smart filters + live reviews) | [Live ↗](https://priceline-clone-rosy.vercel.app) | [Repo](https://github.com/rishabhqueens/priceline-booking-demo) |
| 12 | **Venn** | Fintech / Business Banking | Internal Approval Policy Maker + Smart investing features | [Live ↗](https://venn-rishabh.vercel.app) | [Repo](https://github.com/rishabhqueens/venn-payments-demo) |
| 13 | **Docebo** | Talent / L&D (TAM Ops) | ⚙️ *n8n workflow + GPT‑4o agent* — TAM Pre-Call Intelligence (automated account health briefing) | [Live ↗](https://tam-vercel.vercel.app) | [Folder](docebo-tam-precall) |

> ### ⚙️ A note on #13 — Docebo TAM Pre-Call Intelligence
> Unlike the other entries (which reimagine a product's **front end**), this one is primarily a
> **workflow-automation + AI project**. The web page is only the trigger and report viewer; the substance is
> an **n8n workflow** that scrapes account data across APIs, computes benchmarked metrics, and wraps
> **OpenAI GPT‑4o** to synthesise a pre-call briefing. Full write-up and importable workflow in the
> [project folder ↗](docebo-tam-precall).

---

## How to analyse/read these

**Each repo has the same shape.**  
  - `README.md` with *Live demo* link
  -  About the company or product
  -  The business case analysis (Problem / Approach / Outcome)
  -  What I built with some screenshots
    
If you're skimming, jump to **case aanalysis** , that's where the thinking lives.

**Tech is intentionally mixed.** Most demos are Next.js or Vite + React. The choice in each case was about getting to the *idea* fast, not about the framework.

**Disclaimers are real.** Every demo is unaffiliated and built on the outside. See [DISCLAIMER.md](DISCLAIMER.md) for the full notice.

---

## Contact

If you're hiring product managers and any of this resonates, I'd love to talk. You can reach me at **rishabh.uniyal@queensu.ca**.
