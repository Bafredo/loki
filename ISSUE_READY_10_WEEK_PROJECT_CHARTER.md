# Ten-Week Internship Project Charter

**Project title:** Reconciliation Intelligence System for Asset Operations  
**Start date:** 2 June 2026  
**Duration:** 10 weeks  
**Review cadence:** Formal review at the end of every two-week interval  
**Working model:** Incremental delivery, production-style engineering, documented reasoning, and live review  
**Primary objective:** Build a robust reconciliation system that ingests imperfect operational records, reconstructs authoritative asset state, detects exceptions, explains decisions, and supports operational review.

## 1. Project Context

During the interview stage, you worked with a small makerspace asset-ledger problem. That exercise tested whether you could process unordered events, apply policy rules, reconstruct final item state, identify anomalies, and explain edge cases. This internship project extends the same concepts into a more demanding system. The goal is no longer to produce a small offline script. The goal is to build a disciplined, reviewable, extensible reconciliation product that could plausibly support real operational teams.

The project simulates an organization that lends, repairs, transfers, retires, audits, and tracks physical assets across multiple locations. Records come from several imperfect sources: inventory exports, event logs, staff adjustments, maintenance notes, audit snapshots, reservation records, and manual corrections. These sources do not always agree. Some records are duplicated, late, missing, inconsistent, unauthorized, or ambiguous. Your system must convert messy inputs into a defensible operational view.

> **Core principle:** The system must not merely produce an answer. It must explain why the answer is valid, which records were trusted, which records were rejected, which records were accepted with warnings, and what a human reviewer must investigate.

## 2. What You Are Building

You will build a **Reconciliation Intelligence System** with a command-line or service-based backend, durable data storage, deterministic processing, exception handling, generated reports, tests, and reviewer-facing documentation. A web interface is optional in the first six weeks but becomes valuable in the final four weeks if the backend is stable. A clean API, rich reporting, and strong tests are more important than visual polish.

The system must support the following end-to-end workflow.

| Workflow Stage | Meaning | Minimum Expectation |
|---|---|---|
| Ingest | Load files from multiple operational sources. | Validate schemas, preserve raw records, and report ingestion errors without crashing. |
| Normalize | Convert source-specific records into a canonical event format. | Produce typed canonical events with timestamps, actors, item IDs, source IDs, and trace metadata. |
| Reconcile | Replay events and policies to produce authoritative state. | Use deterministic ordering, idempotency, policy-driven transitions, and explicit rejection logic. |
| Explain | Record why each decision was made. | Maintain decision logs, reason codes, state-before/state-after snapshots, and unresolved questions. |
| Report | Produce operational outputs for different audiences. | Generate final asset state, exception queues, student/user summaries, audit gaps, policy breaches, and management summaries. |
| Review | Allow a human reviewer to resolve or annotate exceptions. | Support reviewer notes, exception status, appeal/reopen flow, and repeatable re-runs. |
| Prove | Demonstrate correctness and maintainability. | Include tests, hidden-data readiness, documentation, architecture notes, and reproducible execution. |

## 3. Expected Technical Scope

You may choose your implementation stack, but you must be able to justify it. Python, TypeScript, Java, C#, or Go are recommended. You may use SQLite or PostgreSQL for persistence. If you build a web/API layer, keep it simple and focus on correctness before interface design.

The final system should include at least these modules.

| Module | Required by Week | Purpose |
|---|---:|---|
| Data ingestion and schema validation | Week 2 | Load raw inputs, validate structure, and preserve ingestion evidence. |
| Canonical event model | Week 2 | Convert different input sources into one event representation. |
| Reconciliation engine | Week 4 | Apply policies and state transitions deterministically. |
| Policy engine | Week 4 | Read configurable rules rather than hard-coding business logic. |
| Exception and anomaly framework | Week 4 | Classify errors, warnings, conflicts, and review-required cases. |
| Persistence and audit trail | Week 6 | Store raw records, normalized events, runs, decisions, final states, and reviewer notes. |
| Reporting layer | Week 6 | Generate CSV/JSON/Markdown reports and operational summaries. |
| Review workflow | Week 8 | Add human review states, decisions, annotations, reopen logic, and accountability. |
| API or CLI interface | Week 8 | Provide repeatable ways to run jobs, inspect results, and retrieve reports. |
| Capstone hardening | Week 10 | Improve reliability, tests, documentation, performance, and demonstration quality. |

## 4. The Ten-Week Delivery Plan

Work will be issued in five two-week packets. Each packet builds on the previous one. You must submit working code, generated outputs, tests, documentation, and a short reflection at every review point. Partial implementation is acceptable if it is clearly documented; unexplained or non-runnable work is not acceptable.

| Interval | Theme | Review Outcome |
|---|---|---|
| Weeks 1–2 | Data contracts, ingestion, canonical modeling, and baseline reconciliation design. | You can load messy files, validate them, normalize records, and explain your planned architecture. |
| Weeks 3–4 | Deterministic reconciliation engine, policy rules, and anomaly classification. | You can replay events correctly, produce authoritative state, and explain every rejected or warning record. |
| Weeks 5–6 | Persistence, auditability, reporting, and repeatable runs. | You can store reconciliation runs, compare runs, generate reports, and preserve decision evidence. |
| Weeks 7–8 | Human review workflow, exception lifecycle, API/CLI access, and operational usability. | You can move exceptions through review states and support reviewer actions without corrupting ledger history. |
| Weeks 9–10 | Hardening, hidden datasets, performance, documentation, and final demonstration. | You can defend the system under changed rules, unseen data, and reviewer questioning. |

## 5. Non-Negotiable Engineering Standards

This project is intentionally demanding. The standard is not perfection, but the work must be serious. The minimum expectation is that every submission is runnable from clean instructions, every major rule is tested, every known limitation is documented, and every report is generated by code rather than manually edited.

| Standard | What This Means in Practice |
|---|---|
| Reproducibility | A reviewer can clone or unzip your project and run it using the exact command in your README. |
| Determinism | The same inputs and policies produce the same outputs every time. |
| Traceability | Every final state can be traced back to raw records, normalized events, accepted decisions, rejected decisions, and warnings. |
| Policy-driven behavior | Business rules live in configuration or clearly isolated rule modules. They are not scattered through unrelated code. |
| Testability | Edge cases are tested, not merely described. Tests should catch real reconciliation errors. |
| Reviewer empathy | Reports and documentation should help a human understand what happened without reading all source code. |
| Integrity | Generative AI use is discouraged unless explicitly permitted by the supervisor. Any generative AI, peer, tutorial, or external assistance must be disclosed precisely, and you must be able to explain and modify your own work. |

## 6. Baseline Data Domains

The project begins with asset-lending reconciliation but grows to include richer operational domains. You will receive or create controlled datasets for these domains as each packet is issued.

| Domain | Example Records | Reconciliation Challenge |
|---|---|---|
| Inventory baseline | Asset ID, location, condition, status, holder, due time. | Starting state may be incomplete or internally inconsistent. |
| Checkout and return events | User actions, staff actions, timestamps, conditions, notes. | Events may be late, duplicated, unauthorized, or out of order. |
| Reservations | Holds, cancellations, expirations, priority users. | Reservations may conflict with checkouts and staff overrides. |
| Maintenance | Repair tickets, severity, restore actions, parts status. | Maintenance state must not be overwritten by ordinary user events. |
| Location transfers | Movement between branches, labs, storage, or repair vendors. | Assets can be unavailable during transfer and audits may reveal gaps. |
| Audit snapshots | Physical count observations at a point in time. | Snapshots validate or contradict the ledger without always changing state. |
| Manual corrections | Approved adjustments by staff or administrators. | Corrections must be explicit, authorized, auditable, and reversible only through new events. |

## 7. Final Capstone Expectations

By the end of Week 10, your system should be able to ingest a multi-source dataset, run a full reconciliation, persist the run, generate reviewer-ready reports, expose or document an operational interface, and survive a live review using a hidden dataset or policy change. A successful final submission will show that you can reason about stateful systems, messy data, user-facing reliability, and disciplined software delivery.

The final system does not need to be enterprise software. It does need to be **coherent, honest, testable, and defensible**. If you make a simplifying assumption, document it. If a rule is incomplete, say so. If your model cannot represent a case, explain what would need to change. The project rewards clear engineering judgment more than decorative features.

## 8. Required Recurring Submission Items

At the end of every two-week packet, submit the following items.

| Item | Required Content |
|---|---|
| Source code | Current implementation with clear structure and no generated-output-only submissions. |
| README update | Exact setup, exact run command, exact test command, current feature status, and known limitations. |
| Design note | Architecture decisions made during the interval and trade-offs considered. |
| Generated outputs | Reports or database exports produced by the system for the packet dataset. |
| Tests | Automated tests where practical, plus test plan updates for unautomated cases. |
| Trace evidence | At least three manually explained records or decisions from the interval dataset. |
| Reflection | What worked, what failed, what you would change, and what help you need next. |
| Assistance disclosure | Any generative AI, peer, website, video, library, template, or debugging assistance used during the interval, with exact scope and files affected. |

## 9. How Reviews Will Work

Every two weeks, your work will be reviewed using the same pattern. First, your project must run. Second, your outputs will be compared against expected behaviors and hidden cases. Third, you will be asked to explain one design decision, one edge case, and one limitation. Fourth, you may be asked to make a small rule change or describe how you would implement it.

| Review Segment | Purpose |
|---|---|
| Reproducibility check | Confirms that the submitted instructions and code are usable by someone other than you. |
| Output review | Checks whether generated reports match the expected state and anomaly behavior. |
| Code walkthrough | Evaluates whether the design is understandable and whether logic is placed responsibly. |
| Edge-case discussion | Tests whether you understand the difficult records rather than merely producing files. |
| Change exercise | Tests whether the system can adapt without collapsing under a small requirement change. |
| Retrospective | Builds the habit of honest engineering reflection. |

## 10. AI and Assistance Policy

You may use documentation, official language references, textbooks, library manuals, and ordinary debugging resources. Unless permitted by your supervisor explicitly, use of generative AI tools is discouraged as this is a foundational technical build internship program aimed at developing your engineering depth. Nonetheless, if generative AI is used, you must disclose exactly how it was used. Disclosure does not automatically reduce your evaluation; inability to explain or modify submitted work does.

Do not submit code, tests, documentation, reports, generated outputs, or architecture that you cannot defend. The review process will include live questioning, changed requirements, hidden datasets, trace explanations, and small live modification prompts. A polished project with shallow ownership will score lower than a modest project that is honest, runnable, testable, and well understood. The standard is engineering depth, not AI-generated polish.

## References

[1]: Martin Fowler, “Event Sourcing,” https://martinfowler.com/eaaDev/EventSourcing.html  
[2]: OWASP Foundation, “Application Security Verification Standard,” https://owasp.org/www-project-application-security-verification-standard/  
[3]: PostgreSQL Documentation, “Transactions,” https://www.postgresql.org/docs/current/tutorial-transactions.html
