---
name: Backend Scaffold — aiSupportTicket
description: Key decisions and gotchas from the initial backend scaffold for the AI support ticket triage system
type: project
---

Project root: /Users/lakshaysolanki/Codish/aiSupportTicket/backend/

## Stack
Node.js + Express + TypeScript, SQLite via better-sqlite3, Zod, uuid, Jest + ts-jest

## Key decisions

### better-sqlite3 version
The spec said `^9.4.3` but that version fails to build from source on Node 24 (arm64/darwin) because it predates Node 24's C++20 requirement. Bumped to `^12.8.0` (latest stable at time of scaffold). The `@types/better-sqlite3` package lives at `^7.x` (not `^9` as the spec said).

**Why:** Node 24 requires C++20 for native addons; older better-sqlite3 versions do not compile.
**How to apply:** If you see native build failures for better-sqlite3, check the installed Node version and update better-sqlite3 to a version with prebuilt binaries for that Node release.

### Module system
CommonJS (`"module": "commonjs"` in tsconfig) for full Jest/ts-jest compatibility without ESM interop complexity.

### tsconfig rootDir
Set to `./src` only. The `tests/` directory is excluded from tsc compilation (handled by ts-jest at runtime). This is intentional — tsc --noEmit targets `src/**/*` only.

## Implemented files (non-stubs)
- src/types/index.ts — Category, Priority, Ticket, AnalyzeRequest, GetTicketsResponse, ApiError
- src/analyzer/analyzer.types.ts — AnalysisResult, CategoryScores, KeywordsConfig
- src/config/keywords.json — full keyword lists, urgency/security terms, thresholds
- package.json — all deps pinned
- tsconfig.json — ES2020, commonjs, strict
- jest.config.js — ts-jest preset, tests/ root, coverage from src/analyzer/**

## Stub files (// TODO: implement in a later phase)
- src/analyzer/analyzer.ts
- src/controllers/ticket.controller.ts
- src/db/database.ts
- src/middleware/errorHandler.ts
- src/repository/ticket.repository.ts
- src/routes/ticket.routes.ts
- src/services/ticket.service.ts
- src/app.ts
- tests/analyzer.test.ts

## tsc result
`npx tsc --noEmit` exited with no output (clean — zero errors) after npm install with corrected package versions.
