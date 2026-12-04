# Why the architecture is built this way

Short reasons for the main choices in `ARCHITECTURE-SPINE.md`. Reasons for requirement changes are in PRD §0.1.

| Choice | Why | Alternative not chosen |
|---|---|---|
| One application and one local database | One user, runs on one machine, and the lecturer recommended a simple architecture | Several services and a hosted database: more to set up, with no gain for one user |
| Server-rendered HTML pages | The screens are tables, forms, file upload and approval. One codebase to build and test | A separate JavaScript app (for example React): two codebases and an extra data layer |
| Python with FastAPI | One language for web, rules and Excel; the lecturer suggested `openpyxl` as an example | Django: more framework than needed |
| SQLite | No installation or account; the examiner can run it locally (NFR-3) | PostgreSQL: needs a server |
| Rules in a separate domain layer (AD-1) | Each rule is written once and can be tested without web or database | Rules inside pages and queries |
| Imports stored and evaluated before approval (AD-3, AD-4) | Job data never changes before the planner approves, and approval applies what was shown | Writing the file directly to job data |
| History of every change (AD-15) | Each value can be traced to an import or a planner action (NFR-2) | Keeping only the latest value |
| Local access only (AD-12) | Version 1 has no login | Hosting it on a network |

`../technology.md` describes a different system and was not used as a basis.
