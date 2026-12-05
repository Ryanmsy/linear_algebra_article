# Learning Log

Concepts, libraries and design patterns used in this project, with the *why* behind each.
Newest steps are appended at the bottom.

---

## Step 1 — Repo safety & the Excalidraw cleaner (`tools/clean_excalidraw.py`)

### Soft delete (tombstones)
- **What:** Instead of erasing a record, the app sets a flag (`isDeleted: true`) and keeps the data.
- **Why Excalidraw does it:** Collaborative apps need to tell other clients "this was deleted", so the record must survive.
- **Lesson:** "Deleted in the UI" ≠ "gone from the file". Always inspect the raw data before publishing.
  Databases do this too (`deleted_at` columns) — the same leak risk applies to data exports.

### Pipeline of pure functions
- **What:** `clean_scene` runs `drop_soft_deleted → drop_private_frames → drop_orphaned_bound_text → scrub_dangling_references`.
  Each step takes a list and returns a *new* list without mutating its input (a **pure function**).
- **Why:** Each step can be tested in isolation, reordered, or extended. This is the same idea as an
  ETL / data-pipeline stage — a core Data Engineering pattern.

### Referential integrity
- **What:** After removing elements, other elements may still point at them (`boundElements`, `startBinding`, `containerId`).
- **Why it matters:** Same as foreign keys in SQL — dangling references cause load errors or "ghost" data.
  `scrub_dangling_references` is a manual *cascade delete*.

### Fail-safe / defense in depth
- **What:** After cleaning, the script searches the output for deny-listed terms and refuses to write if any are found.
- **Why:** Structural cleaning *should* be enough, but a second independent check catches mistakes
  (e.g. a private note left visible). Two layers > one.
- **Detail:** The deny-list lives in the gitignored `design/denylist.txt`. Hardcoding the terms in the
  script would itself leak the private information into the public repo.

### Python features used
- `from __future__ import annotations` — lets type hints reference types lazily.
- **Type aliases** (`Element = dict[str, Any]`) — give a domain name to a generic type for readability.
- **Custom exception** (`DenylistViolation`) — callers can catch *this specific* failure rather than a generic `Exception`.
- **Set comprehension** for O(1) id lookups (`remaining_ids = {e["id"] for e in elements}`).
- `argparse` — standard-library CLI parsing; `main(argv)` takes arguments so tests could call it directly.
- `raise SystemExit(main())` — returns a proper exit code (0 = ok, 1 = failure) so CI/scripts can detect errors.

### Testing (pytest)
- **Arrange–Act–Assert** in each test; a small **factory helper** (`make_element`) builds test data
  so each test states only the fields it cares about.
- Run: `uv run --no-project --with pytest pytest tools -q`
  (`--with` gives a throwaway environment — no install needed for a tiny tool).

### Git hygiene
- `.gitignore` is written **before** `git init`, and verified with `git check-ignore -v <path>`,
  so private files can never be accidentally staged.

---

## Step 2 — FastAPI backend (`backend/app/`)

### Application Factory (`create_app(settings)` in `main.py`)
- **What:** A function builds and returns the app instead of a global `app = FastAPI()`.
- **Why:** Tests create an app pointed at temporary fixture data; production uses real `data/`.
  Run with `uvicorn app.main:create_app --factory`.

### Repository pattern (`repository.py`)
- Routes call `repository.get(id)`; only the repository knows data lives in JSON files.
  Swapping to Postgres later changes one file, not every route.
- **Fail fast / eager loading:** all 9 files are validated at startup. A bad file breaks the deploy,
  not a reader's page view.
- **`typing.Self`:** return type for a classmethod that constructs the class (works for subclasses too).

### Dependency Injection (`Depends(get_repository)` in `routes.py`)
- FastAPI calls `get_repository` and passes the result into the route.
- `Annotated[ModuleRepository, Depends(...)]` stored as `RepositoryDep` = reusable, typed dependency.

### Enum validation (`ModuleId(StrEnum)`)
- Typing the path parameter `module_id: ModuleId` makes FastAPI reject unknown ids with **422**
  and list valid values in `/docs` automatically — *parse, don't validate*.
- One parameterized route replaces 9 copy-pasted endpoints (**DRY**).

### Pydantic models as the data contract (`models.py`)
- `extra="forbid"` turns a JSON typo (`targt_frame`) into a startup error instead of silently ignored data.
- `frozen=True` = immutable objects, safe to share from an in-memory cache.
- **Inheritance:** `ModulePayload(ModuleSummary)` reuses `id`/`title`.

### 12-factor config (`config.py`, pydantic-settings)
- Environment-specific values (`ALLOWED_ORIGINS`, `DATA_DIR`) come from env vars, with safe local defaults.
- **CORS** (Cross-Origin Resource Sharing): browsers block a page on `vercel.app` from calling `onrender.com`
  unless the API explicitly allows that origin. We allow only configured origins and only `GET`.

### Testing
- **Fixtures** (`conftest.py`): `data_dir` builds a valid content folder in `tmp_path`; `make_client` is a
  *fixture factory* so a test can override settings (e.g. CORS origin).
- `@pytest.mark.parametrize` runs one test body for all 9 module ids.
- Run: `cd backend && uv run pytest` · lint: `uv run ruff check .`

### Lesson: dependency availability on new Python versions
- `python-docx` needs `lxml`, which had no prebuilt Windows wheel for Python 3.14, so it would need a C compiler.
  A `.docx` is just a ZIP of XML files, so the standard library (`zipfile`, `xml.etree`) can read it.
  Fewer dependencies = less to break.

---

## Step 3 — Content extraction (`backend/scripts/extract_docx.py`, `backend/data/*.json`)

### File formats are often just ZIP + XML
- `.docx`, `.xlsx`, `.pptx` are ZIP archives. `zipfile` opens them; `xml.etree.ElementTree` parses `word/document.xml`.
- **XML namespaces:** tags look like `{http://...}t`; we build prefixes (`W`, `M`) once and reuse them.

### Recursive descent + structural pattern matching
- Word equations (OMML) are trees: a fraction contains a numerator tree and a denominator tree.
  `omml_to_latex` calls itself on children (**recursion**) and uses `match tag:` / `case "f":`
  (**structural pattern matching**, Python 3.10+) to pick the LaTeX template per node type.
- The `case _:` default recurses into unknown containers, so unsupported structures degrade gracefully.

### Draft generation vs. runtime
- The extractor is a **one-off authoring tool**: its output is reviewed and hand-edited into JSON.
  The API never parses the docx at runtime: content is a reviewed, versioned artifact.

### Content as data, validated like code
- `tests/test_content.py` loads the *real* `data/` folder (**integration test**) and checks conventions
  (frame names, balanced `$` math delimiters). A content typo now fails tests, not production.
- `@pytest.fixture(scope="module")`: load the files once per test module instead of once per test.

---

## Step 4 — Next.js frontend (`frontend/src/`)

### Server vs. Client Components (React Server Components)
- Files without `"use client"` run on the **server** (e.g. `app/page.tsx`, `app/module/[id]/page.tsx`).
- `"use client"` marks the boundary where code also runs in the browser (hooks, `window`, event handlers).
- **Gotcha we hit:** client components are *still pre-rendered on the server*. `useState(loadScene)` ran
  `fetch("/assets/...")` on the server, where a relative URL is invalid. Fix: pass the *function*
  `initialData={loadScene}` so Excalidraw calls it only in the browser.

### Dynamic import / SSR boundary (`components/Canvas.tsx`)
- `dynamic(() => import("./ExcalidrawCanvas"), { ssr: false })` = **code splitting + client-only rendering**.
  Excalidraw uses `window` at import time, so it can never run on the server.
- Rule: `ssr: false` is only allowed inside a Client Component.

### Observer pattern (`hooks/useActiveTier.ts`)
- `IntersectionObserver` notifies us when a section enters a region of the viewport (no scroll listeners).
- **rootMargin trick:** `-45% 0px -45% 0px` shrinks the watched region to a thin band in the middle of
  the screen. Better than `threshold: 0.5`, which never fires for a section taller than the screen.
- **Callback refs:** `ref={register("analogy")}` lets one hook track many DOM nodes in a `Map`.

### Custom hooks & derived state (`hooks/useModule.ts`)
- A **custom hook** packages fetch + loading + error + retry so components stay declarative.
- **Discriminated union** state (`status: "loading" | "error" | "success"`): TypeScript only lets you
  read `data` after checking `status === "success"`.
- **Derived state:** "loading" isn't stored; it's computed (the last result belongs to an older request).
  Avoids `setState` inside an effect, which React's lint rules flag.
- **AbortController** cancels the in-flight request on unmount/retry (effect cleanup).

### Typed API client (`lib/api.ts`, `lib/types.ts`)
- TypeScript interfaces mirror the Pydantic models: one contract, enforced on both sides.
- `as const` + `(typeof MODULE_IDS)[number]` derives a union type from a runtime array (single source of truth).
- **Type guard** `isModuleId(value): value is ModuleId` narrows `string` → `ModuleId` after a runtime check.
- `NEXT_PUBLIC_API_URL` is inlined into the browser bundle **at build time**; set it before `next build` on Vercel.

### Fallback chain (`lib/scene.ts → resolveCameraTarget`)
- `tierFrame ?? moduleFrame ?? null`: graceful degradation. Content and diagrams can evolve independently.

### Next.js 16 specifics (read from `node_modules/next/dist/docs`, per `AGENTS.md`)
- `params` is a **Promise** (`await params`). `PageProps<"/module/[id]">` is a generated global type
  (`npx next typegen`).
- **Cache Components** is on by default: `dynamicParams` isn't allowed; reading `params` should happen
  inside `<Suspense>` so the page shell renders instantly (streaming). Side effect: `notFound()` inside a
  stream is a "soft 404" (HTTP 200 + 404 page + `noindex`).

### Dependency hygiene
- `npm audit` reports issues in **transitive** deps (via Excalidraw → mermaid). Use `npm ls <pkg>` to trace
  where a package comes from before reacting. Never run `npm audit fix --force` blindly: it can install
  breaking major versions.
