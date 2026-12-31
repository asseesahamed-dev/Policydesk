# Production readiness checklist

Mark each line pass, gap or not verified, with proof.

| Area | Question | Proof to show |
| --- | --- | --- |
| Security | Are access checks on the server and tested? | test output |
| AI safety | Do injection and misuse cases pass? | evaluation report |
| Privacy | Can a user export and erase data? | test output, demo |
| Scale | Load test against the target? | load test output |
| Reliability | What happens when the model is down? | drill |
| Recovery | When was a restore last timed? | backup output |
| Observability | Can one request be traced by id? | log lines |
| AI quality | Did the golden set pass today? | reports/eval.json |
| Cost | Budget, alert and price model? | pricing output |
| Delivery | Pipeline green and rollback rehearsed? | CI link, drill notes |
| Ownership | Runbook, contacts and known risks? | docs |

## Launch hygiene: legal and trust
Not legal advice. A qualified person must check what applies to your product and country.

| Item | PolicyDesk status | Launch mark |
| --- | --- | --- |
| Privacy policy | Draft completed with example details in `docs/privacy-policy-template.md` | gap (needs legal review) |
| Terms of service | Draft completed with example details in `docs/terms-template.md` | gap (needs legal review) |
| Refund policy | Not applicable for internal staff tool; needed if sold externally | not applicable (v1 internal) |
| Cookie policy | One strictly necessary `session` cookie documented on My data & privacy notice | pass |
| Cookie consent banner | Not needed while only strictly necessary cookie is used | pass |
| Consent on forms | Purpose and warning notice shown on Ask and My data pages | pass |
| Collect only needed data | Email, role, department, PII-masked questions | pass |
| Review third-party code and services | Dependencies pinned in `requirements.txt` and Dependabot enabled | pass |
| No dark patterns | Download and Erase are single-click actions on My data | pass |
| No hidden fees | Pricing model documented in `scripts/pricing.py` and `docs/PRD.md` | pass |
| No fake reviews | None; fictional demo data labeled in footer | pass |
| No unsupported claims | Disclaimer shown below Ask form ("can be wrong. Check the source") | pass |
| Alt text | Verified by `scripts/ui_check.py` | pass |
| Colour contrast | Checked by `scripts/ui_check.py` | pass |
| Keyboard use | Sign-in checked by `scripts/browser_check.py`; full-app manual keyboard pass pending | not verified (manual pages) |
| Business details | Example footer/privacy details added as draft; finalize legal entity before public launch | gap (needs final entity) |
| Children's data | Internal staff tool only; not for children | pass (internal staff scope) |
| Unsubscribe link | No marketing emails sent | not applicable |
| Licensed images and fonts | Own SVG favicon, system fonts | pass |
| Data deletion | Built and tested (`GET/DELETE /api/me/data`, `scripts.purge`) | pass |

## Page quality (signs of an unfinished site)
| Sign | Rule |
| --- | --- |
| Default tab title, default icon, placeholder text, invented testimonials | Never release with these |
| Purple gradients, sparkle icons, glowing shapes, glass or bento cards, dot grids | Use only for a reason you can state |
| Same icon set, font and three-card layout as every template | Choose to fit the user's task |
| Emoji in headings, dashes everywhere, hover effects on everything, three price tiers by habit | Remove what does not help |
