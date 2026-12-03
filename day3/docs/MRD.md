# Market requirements: PolicyDesk

> Status: Draft baseline. Live staff interviews have not been conducted yet (`0` interviews completed, measured), so all targets and thresholds below are marked **(assumed)** until validated in a pilot.

## Problem
Employees spend unnecessary time hunting through long policy documents or messaging HR, IT, and Finance for routine rules. Replies take too long and often vary depending on who answers.

## Who the users are
| User | What they need | Current pain |
| --- | --- | --- |
| Employee | A fast, accurate policy answer backed by a source citation, or an easy way to raise a ticket when no rule covers their case | Searches multiple scattered files or waits on chat replies |
| Support agent | Fewer repetitive policy questions and tickets routed cleanly to the right queue | Answers the same policy questions every day and manually sorts unclear requests |
| Administrator | Access control by organisation and department, predictable AI spend, and a verifiable audit trail | No visibility into who accessed what, what answers were given, or what changed |

## Alternatives (including doing nothing)
| Option | Strengths | Weaknesses |
| --- | --- | --- |
| Do nothing | Zero build or license cost (`$0`, measured) | Lost staff time and inconsistent answers continue |
| Static FAQ page or folder search | Low cost, predictable output | Employees still read long documents and answers go stale |
| Buy an off-the-shelf tool | Faster initial rollout | Ongoing license cost, vendor lock-in, and external data residency risks |
| Build PolicyDesk | Enforces department-level access rules in SQL before retrieval and keeps full control over cost and auditability | Engineering, maintenance, and model operating costs |

## Product intent
Give signed-in staff short, cited answers strictly from company documents they are permitted to read—and let them draft and confirm a helpdesk ticket when no relevant document exists.

## What success looks like (pilot targets)
* **Pilot scope:** Up to `50` users (assumed) over `1` month (assumed).
* **Answer quality:** At least `60%` (assumed) of real pilot questions answered with a valid document and section citation.
* **Ticket deflection:** At least `30%` (assumed) fewer repeat policy questions reaching the helpdesk after `1` month (assumed).
* **Access isolation:** `0` (assumed target) answers or search hits that expose a document outside the user's organisation or allowed departments.

## When we would stop (stop conditions)
* **Quality failure:** Fewer than `40%` (assumed) of pilot questions receive a correctly cited answer after `2` rounds (assumed) of retrieval and document fixes.
* **Security failure:** `1` or more (assumed) cross-department or cross-tenant data leaks that cannot be reproducibly fixed and covered by automated tests.
* **Cost failure:** Monthly AI and hosting running cost exceeds the estimated value of staff time saved for `2` consecutive months (assumed).

## Key risks and cheap validation tests
1. **Unmaintained policy docs:** Answers are only as current as the source files. *Cheap test:* audit `10` (assumed) top policy questions against current docs before launch.
2. **Low adoption vs. DMing colleagues:** Staff may keep messaging HR/IT out of habit. *Cheap test:* shadow `5` (assumed) support requests for `1` week (assumed) and check whether PolicyDesk answers them cleanly.
3. **Model errors or hallucinations:** Staff stop trusting the tool after one wrong rule. *Cheap test:* run `50` (assumed) golden test questions and enforce citation checks (`0` uncited answers allowed, assumed).

## Interview findings (pending)
Target: interview `5` staff members (assumed) across Employee, Support, and Admin roles using:
1. Tell me about the last time you looked for a company rule. What did you do?
2. How long did it take, and how did you verify the answer was right?
3. What would make you trust—or stop trusting—an automatic answer?
