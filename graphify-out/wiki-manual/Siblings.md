# Siblings

This Graphify graph and wiki cover **this repo only**. Do not ingest sibling trees (`graphify update` on another folder, copy `graph.json`, or dump their AST into `wiki/`).

Point at siblings. Do not contain their data.

Conversations catalog (decisions): `../KnowledgeBaseWorkingFolder/catalog/conversations/` — cite InfoBlock `id`.

**This repo:** Session Bench (`session-bench`).

| Product | Disk | GitHub | Wiki door | Owns |
|---------|------|--------|-----------|------|
| Permit Automation Suite | `../permit-automation-suite` | `BlackWolfNews/permit-automation-suite` | `graphify-out/wiki/index.md` + `wiki-manual/` | OrderForm, onboarding, SaaS chrome, leftover factory/stubs until delete sitting |
| PermitEstimator | `../permit-estimator` | `BlackWolfNews/permit-estimator` | `graphify-out/wiki/index.md` + `wiki-manual/` | OSOW public estimate HTTP/MCP; lab html/ oracle |
| Carrier Vehicle Lookup | `../carrier-vehicle-lookup` | `BlackWolfNews/carrier-vehicle-lookup` | `graphify-out/wiki/index.md` + `wiki-manual/` | SAFER/Motus lookup HTTP/MCP; Convex warthog |
| VIN Decoder | `../vin-decoder` | `BlackWolfNews/vin-decoder` | `graphify-out/wiki/index.md` + `wiki-manual/` | Offline NHTSA vPIC TypeScript decoder |
| Known Good Routes | `../known-good-routes` | `BlackWolfNews/known-good-routes` | `graphify-out/wiki/index.md` + `wiki-manual/` | Permit-trained corridor store |
| RRKB | `../rules-regulations-knowledge-base` | `BlackWolfNews/rules-regulations-knowledge-base` | `graphify-out/wiki/index.md` + `wiki-manual/` | Factory, Source27, KnowledgeHunter, DeepSieve; HTTP DRAFT |
| PathTracer | `../path-tracer` | `BlackWolfNews/path-tracer` | `graphify-out/wiki/index.md` + `wiki-manual/` | Portal walks + pay handoff; HITL; never auto-submit |
| FormFiller | `../form-filler` | `BlackWolfNews/form-filler` | `graphify-out/wiki/index.md` + `wiki-manual/` | HITL portal fill assist; never auto-submit |
| Pilot Escort | `../pilot-escort-automation-suite` | `BlackWolfNews/pilot-escort-automation-suite` | `graphify-out/wiki/index.md` + `wiki-manual/` | Rate calculator live; jobs/GPS later |
| Project Timeline | `../project-timeline` | `BlackWolfNews/project-timeline` | `graphify-out/wiki/index.md` + `wiki-manual/` | Registry, MOVE_LOG, Cursor Project bind list |
| MedStack | `../medstack` | `BlackWolfNews/medstack` | `graphify-out/wiki/index.md` + `wiki-manual/` | Personal Rx/supplements PWA |
| X eval improve grow | `../x-eval-improve-grow` | `BlackWolfNews/x-eval-improve-grow` | `graphify-out/wiki/index.md` + `wiki-manual/` | Own-tape census / growth desk |
| X article digest | `../x-article-digest` | `BlackWolfNews/x-article-digest` | `graphify-out/wiki/index.md` + `wiki-manual/` | Inbound article radar; not inside X-eval |
| InfoBlock | `../infoblock` | `BlackWolfNews/infoblock` | `graphify-out/wiki/index.md` + `wiki-manual/` | Portable schema only; live cards stay in KnowledgeBaseWorkingFolder |
| Session Bench **(this)** | `.` | `BlackWolfNews/session-bench` | `graphify-out/wiki/index.md` + `wiki-manual/` | Agent-session benchmark sheets |

## Rules

- After **this repo's** code changes: `bash scripts/graphify-full.sh` if that script exists here.
- Never `graphify update` a sibling from this working tree.
- `xpath-tracer` is a failed 2025 PathTracer attempt; archive only; do not merge.
- KnowledgeBaseWorkingFolder is live cards, not a GitHub product graph.
