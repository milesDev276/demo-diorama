# Stage 27 — Backend Foundation, in Its Own Folder (Implementation Plan)

Follows [Stage-26-Implementation.md](Stage-26-Implementation.md) (print
export, one piece). Resumes the backend track of
[Product-Roadmap.md](Product-Roadmap.md) §3 ("Backend foundation",
numbered 18 there and paused on 2026-11-02).

> **User request (2026-12-14):** "Kế hoạch ở stage 27 sẽ là phát triển
> back end ở folder riêng biệt với folder fe này" — Stage 27 develops the
> backend in a folder separate from this front-end folder. This matches
> the user's decision of 2026-10-20 (the backend is its own repository,
> not npm workspaces in this one) and replaces the roadmap's A1 and open
> question 5.

**Goal:** a running, tested, empty API of our own, next to the web app:
a Fastify server in TypeScript, PostgreSQL in Docker, migrations, tests and
CI, in its own folder and its own git repository. It answers `/health`
and knows what a diorama file looks like. **No user-facing change:** the
web app is not touched in this stage (only its `plan/` docs).

Branch (this repo, docs only): `stage27-backend-foundation`, cut from
`origin/main` at `ae4b49f` (Stage 26 merged) on 2026-12-14.

**Status (2026-12-14):** done (results in §7). The user answered the open questions
(§6): the name `diorama-api`; "Bạn tạo repo luôn" (Claude creates the
GitHub repository); "Chỉ tạo base trước đã, đi vào chi tiết sau cũng
được" (only the base for now: no table in the first migration, see D5);
the ports as proposed.

---

## 0. What Was Found (`main` at `ae4b49f`)

1. **The web app is Next.js 16 with no server code of its own:** no API
   routes, no `fetch()` to a backend, no TanStack Query. Dioramas live in
   IndexedDB (Stage 17, `features/dioramas/storage/`).
2. **The scene file format** is `{ version, savedAt, scene }` with
   `SCENE_FILE_VERSION = 2` (`features/diorama/utils/sceneSerializer.ts`).
3. **The scene validator cannot be shared as it is.**
   `validateAndNormalizeScene` (`utils/sceneValidator.ts`, 210 lines)
   imports 14 editor modules (building presets, run and scatter params,
   the surface map, the street strip, camera presets…): it *repairs* a
   scene into what the editor can draw. Copying it to the server would mean
   copying half the editor and keeping two copies in step.
4. **Dev machine:** Node 22.14, Docker 29.0.1. No local PostgreSQL.
   GitHub CLI logged in as the user's account (HANDOFF §8).
5. **Folders:** the web app is `D:\demo-diorama`. Nothing named like a
   backend exists on `D:\`.

## 1. Decisions

### D1 — Where the backend lives

* A **sibling folder `D:\diorama-api`**, not inside `D:\demo-diorama`
  (so the web app's tooling, `.gitignore`, ESLint and Next.js never see
  it).
* **Its own git repository** and its own GitHub repository
  (`diorama-api`, private). The web app's repository keeps only plans that
  concern both (this doc, the roadmap, HANDOFF).
* The backend gets its own `README.md` (how to run) and its own
  `plan/` folder from Stage 28 on, for stages that only touch the API.
  Stages that touch both (accounts, cloud save) keep their plan here,
  where the product roadmap is.
* The two talk only over HTTP. Neither imports the other's files.

### D2 — Stack (the roadmap's A2, unchanged)

| Concern | Choice |
|---|---|
| Runtime | Node.js 22, TypeScript (strict), ES modules |
| HTTP | **Fastify 5** |
| Database | **PostgreSQL 16** in **Docker Compose** (port 5433, so it never clashes with another PostgreSQL) |
| Queries, migrations | **Drizzle ORM** + **drizzle-kit** (SQL migration files, committed) |
| Validation, config | **Zod** (environment variables and request bodies) |
| Logging | Fastify's built-in **pino**; pretty in dev, JSON in production; no request bodies or cookies logged |
| Tests | **Vitest**; HTTP through `app.inject()` (no open port); DB tests against a separate `diorama_test` database |
| Lint | ESLint 9 + typescript-eslint |
| Dev run | `tsx watch`; build with `tsc` to `dist/` |
| CI | **GitHub Actions**: lint, type-check, test (with a PostgreSQL service), build |

### D3 — The scene file on the server: check the envelope, not the scene

The client stays the only place that *repairs* a scene (0.3). The server
checks what it must trust before storing a file as `jsonb`:

* the shape `{ version: integer ≥ 1, savedAt?: number, scene: object }`;
* `version` not newer than the server knows (`SCENE_FILE_VERSION_MAX = 2`)
  — a newer file is rejected, as the client does;
* `scene.name` a string ≤ 80 characters, `scene.objects` an array of at
  most **2,000** objects, each with a string `id` and `type`;
* the whole file ≤ **2 MB** (roadmap A5);
* `kind: "kit"` files are rejected (the client's `isKitFile`).

It does not check types against the asset list, params or the surface map:
an unknown type in a stored file is the client's business when it opens
it, exactly as with an imported file today. When the web app raises
`SCENE_FILE_VERSION`, the server's maximum is raised in the same stage —
written into the rules (§4).

**Contract fixtures:** the four built-in starters, exported from the app
with **Export** as `.json` files, are copied into the backend's
`test/fixtures/`. The tests prove every one passes the check, and
hand-broken copies fail it. A one-line script in the backend
(`npm run fixtures:check`) re-runs that on any file, so a future export can
be checked by hand.

In Stage 27 this check is a module and its tests only; no endpoint takes a
scene yet (Stage 29, cloud save).

### D4 — What the server does in Stage 27

* `GET /health` → `200 { status: "ok", db: "ok", version }` when
  PostgreSQL answers, `503 { status: "error", db: "down" }` when it does
  not.
* **Config** read once from the environment, checked with Zod, the server
  refusing to start with a clear message on a missing or bad value:
  `NODE_ENV`, `PORT` (default **4000**), `DATABASE_URL`, `WEB_ORIGIN`
  (default `http://localhost:3000`), `LOG_LEVEL`. `.env.example`
  committed, `.env` git-ignored.
* **CORS** for `WEB_ORIGIN` only, with credentials (cookies come in
  Stage 28).
* **One error shape** for every failure:
  `{ error: { code, message } }`; validation errors as `400` with
  `code: "invalid_request"`; unknown routes `404`; anything unexpected
  `500` with no stack trace outside development.
* **Security headers** with `@fastify/helmet`; body size limit 2 MB.
* **Graceful shutdown**: on `SIGINT`/`SIGTERM` stop accepting, finish
  requests, close the database pool.

### D5 — The first migration

**Settled: base only (open question 3).** The first migration proves the
pipeline without a domain table: it enables the `citext` extension (the
case-insensitive text later stages use for emails and handles). `users`
and the other A7 tables come with accounts (Stage 28), where their shape is
decided. `db/schema.ts` exists and is empty of tables.

### D6 — Layout of `D:\diorama-api`

```text
diorama-api/
├── src/
│   ├── server.ts          start: config → app → listen → shutdown hooks
│   ├── app.ts             buildApp(config): plugins, routes, error handler
│   ├── config.ts          Zod schema for the environment
│   ├── db/
│   │   ├── client.ts      pg pool + Drizzle instance
│   │   └── schema.ts      Drizzle tables (none yet)
│   ├── routes/
│   │   └── health.ts
│   ├── errors.ts          error shape, AppError, the handler
│   └── scene/
│       └── sceneFile.ts   D3's envelope check (Zod)
├── drizzle/               generated SQL migrations (committed)
├── test/
│   ├── health.test.ts
│   ├── errors.test.ts
│   ├── config.test.ts
│   ├── sceneFile.test.ts
│   ├── migrations.test.ts migrate an empty test DB, check `citext`
│   └── fixtures/          the four starter exports
├── docker-compose.yml     postgres:16, volume, port 5433, both databases
├── drizzle.config.ts
├── .github/workflows/ci.yml
├── .env.example  .gitignore  eslint.config.js  tsconfig.json
├── package.json           dev, build, start, lint, typecheck, test,
│                          db:up, db:down, db:generate, db:migrate
└── README.md
```

## 2. Files

**New repository `D:\diorama-api`:** everything in D6.

**This repository (docs only):**

* `plan/Stage-27-Implementation.md` — this plan, then its results.
* `plan/Product-Roadmap.md` — A1 replaced by D1; open question 5 settled
  (separate repository); the backend stages renumbered (§3 below).
* `plan/HANDOFF.md` — §1, §7: backend resumed, where it lives, how to run
  both.

### Renumbering (roadmap §3)

| New | Stage | Was |
|---|---|---|
| 27 | Backend foundation | 18 |
| 28 | Accounts | 19 |
| 29 | Cloud save | 20 |
| 30 | Publish and share | 21 |
| 31 | Explore, likes, remix, profiles | 22 |
| 32 | Comments and moderation | 23 |
| later | Print kit, print color and decals | 25, 26 |
| last | Production and launch | 27 |

## 3. Out of Scope

* Any endpoint besides `/health`; accounts, sessions, cookies (Stage 28).
* Any change to the web app's code, TanStack Query, `services/` (Stage 28,
  when the first call is made).
* Deployment, a domain, production PostgreSQL, storage, email (launch).
* A shared package between the two repositories (D3 makes it unneeded).

## 4. Rules Added

* The backend never imports from the web app and the reverse; files cross
  only as JSON over HTTP or as test fixtures.
* A stage that raises the web app's `SCENE_FILE_VERSION` raises the
  server's `SCENE_FILE_VERSION_MAX` and refreshes the fixtures.
* Secrets only in `.env`; `.env` never committed in either repository.

## 5. Verification

* `npm run lint`, `npm run typecheck`, `npm test`, `npm run build` pass in
  `D:\diorama-api`.
* From a clean clone: `npm ci`, `npm run db:up`, `npm run db:migrate`,
  `npm run dev`; `curl localhost:4000/health` → `200`, `db: "ok"`; with
  the container stopped → `503`; back up → `200` without a restart.
* A missing `DATABASE_URL` stops the server with a message naming it.
* A request from `http://localhost:3000` gets CORS headers; from another
  origin it does not.
* The four starter exports pass D3's check; a v3 file, a kit file, a
  2.1 MB file and a file with 2,001 objects fail it with their reason.
* CI green on the first push to GitHub.
* The web app: `npm run build` and `npm run lint` unchanged (no code
  touched).

## 6. Open Questions — Settled (2026-12-14)

1. **Folder and repository name:** `D:\diorama-api`, GitHub
   `diorama-api` — *settled: "Tôi chốt tên diorama-api".*
2. **Who creates the GitHub repository:** **the user creates an empty
   private repository; Claude does `git init`, commits and pushes, then
   works in stage branches with PRs as in this repo**; or Claude creates it
   with `gh repo create` (the user approves that step) — *settled: Claude
   creates it ("Bạn tạo repo luôn"), private.*
3. **First migration:** `users` only; no table yet; all of A7's account
   tables now — *settled: base only, no table (D5).*
4. **Port:** API 4000, PostgreSQL 5433 — *settled as proposed.*

---

## 7. Results (2026-12-14)

**Repository:** `D:\diorama-api`, GitHub
[`milesDev276/diorama-api`](https://github.com/milesDev276/diorama-api)
(private), first commit `ef115b1` on `main`. The work was started in one
session and finished in another.

### What was built

* Every file of D6, plus `src/version.ts`, `src/db/migrate.ts` (the
  migrator, also `npm run db:migrate`), `scripts/checkSceneFile.ts`
  (`npm run fixtures:check`), `docker/init.sql` (creates `diorama_test`),
  `tsconfig.build.json` and `vitest.config.ts`.
* `drizzle/0000_base.sql`: a custom migration, `CREATE EXTENSION citext`
  (`drizzle-kit generate --custom --name=base`).
* Fixtures: the four starters in `test/fixtures/*.diorama.json`, written by
  a one-off script that ran the web app's own
  `serializeScene(starterScene(template))` — the payload Export writes:
  autumn-street-corner (44 objects), back-street (73), residential-lane
  (54), old-shopping-street (42).
* Versions: fastify 5.12, @fastify/cors 11, @fastify/helmet 13,
  drizzle-orm 0.45, drizzle-kit 0.31, pg 8.23, zod 4.6, typescript 6.0,
  eslint 10, typescript-eslint 8.75, vitest 5.1, tsx 4.23.

### Changes against the plan

* **CORS** uses an origin function, so another origin gets no CORS header
  at all (a plain string origin is always echoed back).
* **`docker-compose.yml`:** the healthcheck is
  `pg_isready -h 127.0.0.1` with `start_period: 180s` (on the first start
  the init server listens on the socket only, so the old check passed
  during `initdb`). PostgreSQL runs with `fsync=off`,
  `synchronous_commit=off`, `full_page_writes=off`: Docker Desktop's disk
  on the dev machine took about 2 s per commit and 8 s for
  `CREATE EXTENSION`, so the migration test timed out. Dev and test data
  only; production is decided at launch.
* **CI** creates `diorama_test` as the service's own database (a service
  container cannot run `docker/init.sql`) and also runs
  `npm run fixtures:check`.

### Verification (§5)

| Check | Result |
|---|---|
| `npm run lint`, `typecheck`, `build` | pass |
| `npm test` (PostgreSQL up) | 5 files, **39 / 39** |
| `npm run dev`, `curl /health` | `200 {"status":"ok","db":"ok","version":"0.1.0"}` — `tsx watch` passes `--env-file-if-exists=.env` through |
| Container stopped | `503 {"status":"error","db":"down"}`; started again → `200` without a restart |
| Origin `http://localhost:3000` / another origin | CORS headers with credentials / no CORS header |
| Unknown route | `404 {"error":{"code":"not_found",…}}` |
| No `DATABASE_URL` | exits 1: `DATABASE_URL: DATABASE_URL is required (see .env.example)` |
| `npm run build` + `npm start` (production) | `200`, JSON logs |
| `npm run fixtures:check` | the four starters `ok` (v2); the broken files (v3, kit, 2.1 MB, 2,001 objects) fail in the tests with their reason |
| CI on the first push | green (lint, typecheck, test with PostgreSQL, build, fixtures) |
| The web app | no code touched: only `plan/` docs |

### Known limitations

* GitHub warns that `actions/checkout@v4` and `actions/setup-node@v4` run
  on a deprecated Node 20 runtime; move them to their next major version in
  a later backend stage.
* `npm start` with `NODE_ENV=development` needs `pino-pretty`, a dev
  dependency; production logs are JSON and do not.

### How to run both

```sh
# the API (D:\diorama-api) — Docker Desktop running
npm ci && npm run db:up && npm run db:migrate && npm run dev   # :4000
# the web app (D:\demo-diorama)
npm run dev                                                      # :3000
```

The web app does not call the API yet; the first call comes with accounts
(Stage 28).
