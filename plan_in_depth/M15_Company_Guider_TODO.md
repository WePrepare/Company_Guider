# M15 — TODO · Company Guider


> **Completion: 92%** — 22 of 26 functional requirements met, 4 partially. Every requirement has shipped code and the module is the most complete on the platform by build evidence. Four requirements carry no test — drive variants, ratings aggregation, claim reports and preparation coverage. Everything above runs on a seeded demo set rather than real placement-cell data.
>
> _Method: `(met + ½ × partial) ÷ total`, audited against shipped code, 2026-08-28. One measure applied the same way to all nineteen modules so they compare; it counts requirements, not screens or gates._

Running list for **M15 Company Guider**.
Spec: [M15_Company_Guider.md](M15_Company_Guider.md)

> **Read this first when starting a session on M15.** It is the running state
> of the module: what is done, what is next, and what is deliberately deferred.
> Update it as things land — a stale list is worse than no list, because the
> next session trusts it.

- **Phase:** 3 · **Owner:** E3 · **Ports:** API `8115`, web `5215`
- **Repo:** `Company_Guider`

Legend: ✅ done · 🟡 partly done · ⬜ not started

---

## 0. Ideas and scouting

Things worth building that did not come from the spec — usually from reading
somebody else's implementation. **New ideas go at the top of this section.**

The rule we keep arriving at: borrow a **technique**, not a **component**. The
platform's contracts — character offsets, per-fact provenance, permanent
evidence — are more demanding than general-purpose tools assume, so integration
usually costs more than reimplementing the one idea we actually wanted.

## Scouting verdict: company-research-agent — **do not adopt**

[guy-hartstein/company-research-agent](https://github.com/guy-hartstein/company-research-agent)
(Python/FastAPI + LangGraph + React, Apache-2.0). Multi-agent pipeline that
researches a company via Tavily and writes a markdown report with Gemini and
GPT.

Not because it is bad. Because it is, close to line by line, the architecture
this module's spec was written to reject.

| What it does | What the M15 spec says |
|---|---|
| Generates a synthesised narrative report | **Trap 1**: *"Letting a model write the page from its training data ... the single worst possible failure of this module."* V1 generates **no factual prose at all** |
| On-demand report | *"not as a report generated on demand, but as a **living company page**"* |
| No per-fact source URLs | **FR-15.3 (P0)**: every fact carries source, retrieval date, corroboration count |
| Tavily-driven web discovery | **FR-15.21 (P0)**: hand-curated official URLs, *"no automated domain discovery"* |
| One relevance score (0.4) filters everything | **FR-15.19 / Trap 3**: trust is `source_type x block`, not one number |
| Broad web crawl is the engine | **FR-15.28**: broad allowlisted crawl is **P2, deferred to V2** |

Line 125 of the spec settles it: *"Note what this page does not contain: a
single generated factual sentence."*  That tool's entire output is generated
factual sentences.

It would also add four API keys (Tavily, Gemini, OpenAI, Google Maps) to a
platform whose suite currently runs offline with none.

### ⬜ Worth taking: the node decomposition

`CompanyAnalyzer / IndustryAnalyzer / FinancialAnalyst / NewsScanner` ->
`Collector -> Curator -> Briefing -> Editor`. Separating **gather** from
**curate** from **render** is the right shape, and it maps onto brief assembly
cleanly — we would render structured claims where they render prose.

### ⬜ Worth taking: async job plus polling

Worth noting M01 deliberately **rejected** this: a parse takes 300ms and a queue
would buy nothing. M15 is the opposite case — assembling a page from archives,
submissions and official sources is genuinely slow. This is where the pattern
earns itself.

### ⬜ One legitimate narrow use

FR-15.21 requires hand-curated official source URLs. A tool that **proposes
candidate URLs for a human to approve** is not automated discovery; it is a
research aid for whoever does the curating. Off the student-facing path
entirely, and it does not touch the provenance contract.

---

## 1. Where the module stands

| | |
|---|---|
| Status | **Built, and audited against the spec on 2026-08-28.** |
| Backend tests passing | **260** |
| Release gates (`-m gate`) | **35** — the most of any module |
| Route decorators | **30** |
| Frontend | **12 screens** |
| FR coverage | **22 of 26 met, 4 partially** — see the completion line above |

*This row said "Not started" until 2026-08-28, written before the module was
and left standing after 260 tests, 30 routes and 12 screens had landed. It is
the exact failure the header warns about: the next session reads the file,
believes it, and re-plans work that is done.*
| Spec | Written — see the link above |

_Fill this in when work on M15 begins: tests passing, gates, FR coverage,
and what is actually blocking._

---

## 2. Next

_To fill in._ The spec's §4 functional requirements and §13 acceptance
gates are the natural first pass — copy them in as a checklist, then mark what
already exists.

---

## 3. Deferred — inter-module

Not gaps in M15. Each needs a module that is not built or not wired yet, and
each is listed so it is not mistaken for an oversight.

_To fill in._
