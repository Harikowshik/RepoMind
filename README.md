# RepoMind

[![RepoMind tests](https://github.com/Harikowshik/RepoMind/actions/workflows/tests.yml/badge.svg)](https://github.com/Harikowshik/RepoMind/actions/workflows/tests.yml)

**Explore a Python repository, trace the impact of an edit, and ask questions about the code.**

RepoMind builds a searchable map of a local folder or GitHub checkout. Select a function to see its implementation, the functions it calls, and the callers that may need attention if it changes. Ask a question to get a local explanation or an optional Gemini answer with links back to the source.

The Python indexer reads source files without importing the target application. You can inspect a project without installing its dependencies or supplying its API keys.

[Quick start](#quick-start) · [Guided example](#guided-example) · [Studio guide](#studio-guide) · [Ask and Gemini](#ask-and-gemini) · [Architecture](#architecture) · [Search](#search-modes) · [API](#api-reference) · [Deployment](#docker-and-compose) · [Tests](#testing-and-benchmarks) · [Troubleshooting](#troubleshooting)

## Quick start

Use **Python 3.12**, **Git**, **Node.js 24 or 26**, and **npm** for Studio. The first build downloads packages. Search, graphs, Git analysis, and local answers work without a Gemini key.

Clone RepoMind or open an existing checkout. Run the commands below from the repository root.

```bash
git clone https://github.com/Harikowshik/RepoMind.git
cd RepoMind
```

### Windows PowerShell

```powershell
.\Studio.ps1
```

The [launcher](Studio.ps1) creates a Python environment in `.cache/studio`, installs the backend dependencies, builds the Next.js frontend, and starts the server. It uses uv if available and otherwise uses pip. It looks for the bundled Codex Python first, then falls back to `python` on your PATH.

### Linux and macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-studio.txt
(cd web && npm ci && npm run build)
python -m repomind.studio .
```

### Open Studio

Visit **[http://127.0.0.1:8780](http://127.0.0.1:8780)**. The default project is RepoMind itself. Keep the terminal open. Press Ctrl+C to stop a foreground server.

| Goal | Windows PowerShell | Python with the environment activated |
| --- | --- | --- |
| Explore a different checkout | `.\Studio.ps1 -Root ..\my-project` | `python -m repomind.studio ../my-project` |
| Try the bundled example | `.\Studio.ps1 -Root demo -Port 8781` | `python -m repomind.studio demo --port 8781` |
| Try hybrid search | `.\Studio.ps1 -Hybrid` | `python -m repomind.studio . --hybrid` |
| Try neural search | `.\Studio.ps1 -Neural` | `python -m repomind.studio . --neural` |
| Start with Gemini on port 8782 | `.\Studio.ps1 -Gemini -Port 8782` | Set the two Gemini environment variables, then run `python -m repomind.studio . --port 8782` |

For manual neural setup, first run `python -m pip install -r requirements-services.txt`. A custom port changes the dashboard URL. **8782 is an example port, not a Gemini requirement.** Each server has its own projects and configuration.

<details>
<summary>Python-only alternative without Node.js</summary>

Run `python -m repomind demo` with Python 3.12 and visit [http://127.0.0.1:8765](http://127.0.0.1:8765). This starts the original [lightweight dashboard](repomind/app.html). It uses a different HTTP server and a smaller feature set. The rest of this guide describes Studio.

</details>

## Guided example

Suppose you are changing the loyalty discount and want to know whether the receipt could change. Start Studio with the `demo` folder using the command above and open [port 8781](http://127.0.0.1:8781).

1. Search for **loyalty discount** in **Explorer**. Select `pricing.discount`.
2. Read [pricing.py](demo/pricing.py). Orders of at least 100 receive a 10% discount. The subtotal subtracts it.
3. Under **Change impact**, follow the callers. Select a line number to open the caller at the relevant statement.
4. Open [orders.py](demo/orders.py). It imports `subtotal` as `calculate`. RepoMind resolves the alias, so the graph connects the two files.

```mermaid
flowchart LR
    A["orders.receipt"] -->|line 10| B["orders.checkout"]
    B -->|"line 6, via calculate"| C["pricing.subtotal"]
    C -->|line 7| D["pricing.discount"]
```

The arrows point from caller to callee. Impact analysis walks in the opposite direction. Starting at `discount`, it finds `subtotal` at depth 1, `checkout` at depth 2, and `receipt` at depth 3.

For an order of 100, the discount is 10, the subtotal is 90, and delivery adds 5. The receipt should read `Total due: 95.00`. That gives you a concrete regression case to check after editing the discount rule.

## Studio guide

### Import and switch projects

1. Click **Import repository** if the import panel is closed.
2. Paste a repository URL such as `https://github.com/pallets/flask` or enter `pallets/flask`. Use the repository root. File, branch, and pull request URLs are unsupported.
3. Click **Analyze repository**. Studio downloads and indexes a separate checkout in the background. The existing project remains available if the import fails.
4. Use the header dropdown to switch projects. The selected project ID is remembered per browser tab.

Git uses a shallow, single-branch clone with up to 50 commits. It skips tags, submodule initialization, and Git LFS downloads. Private repositories require existing Git access on the machine doing the clone. Interactive credential prompts are disabled. Never paste credentials into the repository URL.

| Action | What changes |
| --- | --- |
| **Refresh index** | Rescans the selected folder on disk. Unchanged files can reuse their parsed definitions. |
| Reimport the same GitHub repository | Downloads a fresh snapshot and replaces the previous one after successful indexing. |
| Launch with a local folder | Includes your working-tree edits. A remote import cannot see your uncommitted local changes. |

One indexing job runs at a time. Studio keeps the launch folder and up to four imported projects. Adding a fifth distinct import evicts the oldest imported entry. Restarting Studio clears the in-memory project list.

### Explorer

Search by identifier, docstring phrase, or keyword. Results are paged in groups of 60. Selecting a symbol opens its file path, line range, source, outgoing calls, affected callers, and up to five recent Git commits for that file.

- A **symbol** is an indexed definition or a synthetic `<module>` entry for relevant script-level code.
- A **call link** is a distinct caller and target pair.
- A **call site** is one occurrence. Calling the same function on two lines creates one link and two sites.
- **None resolved** means static analysis could not identify an internal connection. The program may still call external libraries or dynamically selected functions.

### Project

Use this view to orient yourself before reading implementation details. It shows external imports by number of files, root `requirements.txt` entries, direct Streamlit calls, and a plain-text preview of the first 48,000 bytes of a root README. Select a library to see importing files, or a Streamlit call to open its source.

Import names and package names can differ. For example, code can import `PIL` while the dependency file lists `Pillow`. The dependency list does not prove a package is installed or used at runtime.

### Graph

| Mode | What it shows | When to use it |
| --- | --- | --- |
| **Connected files** | Groups cross-file calls in both directions around a central file. For multi-file projects, the initial center calls the most distinct files. | Orient yourself or select a neighbor to recenter. |
| **Direct connections** | Callers, the selected symbol, and its immediate callees. | Inspect one function or method. |
| **Call order** | Resolved call sites for a chosen caller, sorted by source line. | Follow a pipeline and jump to the exact call or implementation. |
| **Whole repository** | A searchable graph of indexed symbols and their links. | Filter by a package or class name to narrow a large graph. |

**Why might only one connection appear?** A constructor may have one caller even when the class has many methods. Switch to **Connected files** for the surrounding architecture or choose a method in **Call order**. Source order cannot predict branches, loop counts, asynchronous scheduling, or the evaluation order of nested expressions.

### Changes

Compare the current working tree against **HEAD** to review staged and unstaged edits together, or against **Previous commit** to include the latest commit as well. Studio maps Git diff hunks to current source ranges and follows reverse calls to suggest reachable `test_*` functions. Refresh the index after editing.

Deleted definitions, renamed symbols, indirect callbacks, and tests discovered by a framework can be missed. The suggestions help prioritize tests. Run the actual test suite to verify behavior.

### Insights

The dashboard summarizes up to 500 recent submitted searches for the project label. **p95 latency** is the time within which 95% of those searches completed retrieval. **Match rate** measures how many searches returned at least one result. A query can have a match and still return the wrong function. **Index time** reports snapshot preparation time, excluding the Git download.

## Ask and Gemini

Open **Ask** and check the selected mode. Try a question with a specific goal.

| Question | What to inspect in the answer |
| --- | --- |
| How does this project work from input to output? | README summary, entry points, and major function calls |
| Where is the GitHub repository URL validated? | `clone_command` in [import_repo.py](repomind/import_repo.py) |
| What could break if I change the discount threshold? | Direct callers and downstream uses in the demo |
| How does the retrieval stage combine results? | Ranking methods, call sites, and the implementation behind each citation |

**Local only** builds an explanation from matched README passages, imports, requirements, definitions, docstrings, and call relationships. It works without a model and sends no question to Google. It is a structured source summary, so it may not answer a broad design or reasoning question fully.

**Gemini** generates a natural-language answer. When server credentials are present, this mode is selected by default. Otherwise, choose **Gemini** and open **Gemini settings** to enter a model ID and masked key. You can also use the Windows `-Gemini` prompt or configure the server environment before launch.

| Setting | Purpose |
| --- | --- |
| `GEMINI_MODEL` | A Gemini model ID available to your account that supports text generation |
| `GEMINI_API_KEY` | API key for that account. Keep it outside the repository. |

1. Type a question of up to 500 characters. A suggested question fills the Gemini input. Shift+Enter adds a line.
2. Optionally select **Preview sources**. Review the assembled question, file paths, and excerpts before sharing them. Choose **Send reviewed sources to Gemini** to use that preview.
3. For a direct answer, press **Ask Gemini** or Enter. The dashboard retrieves evidence and submits it automatically.
4. Read the explanation and open the numbered code references. Expand the supporting excerpts to check the answer against the source.
5. Ask a follow-up. The interface can include the previous question for short follow-ups. It does not send the entire conversation. Up to ten answers remain in the current tab until cleared, refreshed, or replaced by a project switch.

**What leaves the machine?** Gemini mode sends the assembled question and selected repository context to Google. A second request includes the draft for review. Both requests may incur charges. The context can include README passages, paths, dependencies, code, and call relationships. Review private material and use local mode when the code must remain on the machine.

The server checks the question and evidence against a fingerprint before submitting them. Citation checks detect missing or out-of-range numbers. Neither check proves that the model interpreted the code correctly. If a request fails, use **Show local answer** when available or switch to **Local only**.

## Architecture

The Next.js frontend is exported as static files. FastAPI serves both those files and the JSON API on one port. Node.js is needed for the build, but a separate Next.js server is unnecessary.

```mermaid
flowchart TD
    UI["Studio · Next.js and React Flow"] --> API["FastAPI"]
    API --> Queue["Indexing job"]
    Local["Local Python folder"] --> Parser["Python AST and file hashes"]
    Queue --> Clone["GitHub checkout"]
    Clone --> Parser
    Parser --> Index["Project snapshot"]
    Index --> Search["Ranked symbol retrieval"]
    Index --> Calls["Call graph and reverse callers"]
    Index --> Docs["README and dependencies"]
    Search --> Evidence["Question evidence"]
    Calls --> Evidence
    Docs --> Evidence
    Evidence --> Summary["Local explanation"]
    Evidence -. optional .-> Gemini["Gemini draft and review"]
    API --> Metrics["SQLite or PostgreSQL metrics"]
```

### From source file to call graph

1. **Discover files.** The scanner walks Python files, skipping hidden paths, common build and dependency folders, symlinks, and files larger than 500,000 bytes. Syntax and decoding failures are recorded where possible. It does not apply `.gitignore` rules.
2. **Parse changes.** The scanner hashes decoded source. A matching file hash allows the next scan to reuse the previous parse. The cache holds unresolved target names so a newly added file can satisfy an earlier import.
3. **Bind names.** The resolver follows named imports, aliases, package re-exports, nested definitions, recursion, and direct constructor assignments. For example, it can link `self.loader = DataLoader()` in `__init__` to `self.loader.run()` in another method.
4. **Record call sites.** Each resolved target retains its source lines. Relevant top-level calls get a synthetic `<module>` caller. A script and a function calling the same helper therefore have distinct edges.
5. **Trace impact.** Reverse edges point from each target to its callers. Breadth-first search visits each reachable caller once, prevents infinite recursion in cycles, and reports a shortest path. With V symbols and E distinct links, building and traversing the reverse graph takes O(V + E) time and space.
6. **Publish the snapshot.** Studio makes the indexed items, metadata, and search object available together. Refresh can reuse parsed files, but retrieval structures are rebuilt for the new snapshot.

### Code map

| Component | Responsibility |
| --- | --- |
| [Studio server](repomind/studio.py) | Project lifecycle, background jobs, API endpoints, preview fingerprints, and static file serving |
| [Importer](repomind/import_repo.py) and [jobs](repomind/jobs.py) | Validate GitHub names, create fresh checkouts, and optionally delegate downloads and parsing to Celery |
| [Index](repomind/index.py) and [scopes](repomind/scopes.py) | File discovery, AST parsing, symbol binding, and call-site resolution |
| [Explorer](repomind/explore.py) and [history](repomind/history.py) | BM25 scoring, reverse traversal, Git history, diff mapping, and suggested tests |
| [Retrieval](repomind/retrieval.py) and [vector search](repomind/vector.py) | Exact-name priority, local latent semantic analysis, embeddings, and rank fusion |
| [Overview](repomind/overview.py) and [questions](repomind/questions.py) | Project metadata and the evidence used by the main Ask interface |
| [Gemini client](repomind/gemini.py) and [review workflow](repomind/workflow.py) | Model requests, reference checks, and the separate LangGraph symbol-review endpoint |
| [Metrics](repomind/metrics.py) | Persistent search counters and timing summaries |
| [Studio page](web/app/page.jsx) and [styles](web/app/style.css) | Navigation, search, source highlighting, project selection, and responsive layout |
| [File map](web/app/FileMap.jsx) and [symbol map](web/app/Map.jsx) | React Flow views, filtering, and call-order navigation |
| [Project panel](web/app/Overview.jsx) and [Ask panel](web/app/Questions.jsx) | Import summaries, Streamlit call sites, question context, Markdown answers, and references |

## Search modes

| Mode | How ranking works | Trade-off |
| --- | --- | --- |
| **BM25** · default | Splits names and code into tokens, gives extra weight to qualified names, and ranks matches by term frequency, rarity, and document length. Exact symbol names receive priority. | Good starting point for identifiers and precise keywords. |
| **BM25 + LSA** | Builds a weighted term matrix, projects it into up to 64 latent dimensions using truncated SVD, and compares query and symbol vectors by cosine similarity. | Learns patterns from the current checkout. Small or repetitive projects may offer little signal. |
| **BM25 + BGE** | FastEmbed encodes symbol names and the first 1,500 code characters with `BAAI/bge-small-en-v1.5`. An in-memory Qdrant collection stores 384-dimensional vectors for cosine search. | First use downloads model weights into `.cache/models`. Indexing can take more CPU time and memory. |

The hybrid modes combine lexical and vector rankings with **reciprocal rank fusion**. A result at zero-based position *i* receives `1 / (60 + i)` from each list in which it appears. This lets both rankings contribute without directly comparing their raw scores.

LSA uses a vocabulary of at most 4,096 terms. Studio falls back to BM25 above 2,000 symbols or when the corpus is too small. If both optional switches are supplied, neural mode takes precedence. Local neural retrieval does not require Gemini.

## API reference

The Studio API uses the same origin as the dashboard. Use the exact `127.0.0.1` host and port printed at startup. POST requests require a matching `Origin` and `Content-Type: application/json`. The launch folder has project ID `local`. Get imported project IDs from the project list.

| Method | Route | Inputs and result |
| --- | --- | --- |
| GET | `/api/projects` | Lists project IDs and labels. |
| POST | `/api/import` | JSON body with `repo`. Returns a background job ID. |
| POST | `/api/refresh?project=local` | Send `{}` to reindex the selected checkout. |
| GET | `/api/jobs/{key}` | Poll the job ID. A completed job returns `ready` and its project ID, or `error` and a message. |
| GET | `/api/search` | Accepts `project`, `q`, `name`, and `offset`. Returns ranked symbols, selection, source, impact, file history, search metrics, and evidence. |
| GET | `/api/graph?project=local` | Lists symbols, source files, outgoing targets, and call-site line numbers. |
| GET | `/api/overview?project=local` | Returns the README preview, imports, requirements, and Streamlit events. |
| GET | `/api/changes?project=local&previous=true` | Compares the working tree with the parent of HEAD. Use `false` for HEAD. |
| POST | `/api/explain` | Main project Q&A endpoint. Send `project` and `q` for a local answer and fingerprint. The online request adds `online: true` and that fingerprint. |
| POST | `/api/ask` | Separate LangGraph review for up to four search results. Send `project`, `q`, and the fingerprint from **search**, plus optional `online`. |

The two question endpoints use different evidence. Do not reuse a search fingerprint for a project explanation.

### Example · inspect a definition and request a local explanation

Start Studio against the RepoMind root. In a second PowerShell terminal, run:

```powershell
$base = 'http://127.0.0.1:8780'
$result = Invoke-RestMethod "$base/api/search?project=local&q=clone_command"
$result.selected | Select-Object name, file, line
$result.impact | Select-Object name, depth, lines

$body = @{
    project = 'local'
    q = 'Where is clone_command used?'
} | ConvertTo-Json

$reply = Invoke-RestMethod "$base/api/explain" -Method Post `
    -Headers @{ Origin = $base } -ContentType 'application/json' -Body $body
$reply.response
```

This example makes no Gemini request. The selected definition should be `repomind.import_repo.clone_command`.

## Docker and Compose

### Single container

Build the [Dockerfile](Dockerfile) and start the included demo. The image uses a separate frontend build stage and runs the application as a non-root user.

```bash
docker build -t repomind .
docker run --rm -p 127.0.0.1:8780:8780 repomind
```

The image includes the demo and RepoMind backend. Other folders on the host are unavailable unless you mount them. The default SQLite data inside this disposable container disappears when the container is removed.

### Worker stack

Set `POSTGRES_PASSWORD` to a random alphanumeric secret in the terminal environment. Keep it available for subsequent Compose commands. Stop any other process using port 8780 first.

```bash
docker compose up --build -d --wait
docker compose ps
docker compose logs studio worker
docker compose down
```

The [Compose configuration](compose.yaml) starts four services:

| Service | Role |
| --- | --- |
| `studio` | Serves the dashboard and API on host loopback. Builds the retrieval index and answers questions. |
| `worker` | Celery worker that clones and parses imported repositories. |
| `redis` | Carries job messages and short-lived results. Parsed source is exchanged through the shared workspace volume. |
| `postgres` | Persists search metrics on a separate named volume. |

Compose waits for service health checks. Redis and PostgreSQL have no published host ports. Ordinary `docker compose down` preserves named volumes. Container Git access is separate from the host's credential manager.

## Configuration and privacy

| Variable or path | Purpose |
| --- | --- |
| `REPOMIND_DATA` | Studio data directory. Defaults to `.repomind` under the working directory. Containers use `/data`. |
| `REPOMIND_DATABASE_URL` | Optional PostgreSQL connection string. Without it, metrics use `metrics.sqlite` inside the data directory. |
| `REPOMIND_REDIS_URL` | Optional Celery broker and result backend. A configured worker must share the checkout directory. Otherwise Studio uses a local executor. |
| `REPOMIND_CONTAINER` | Set to `1` inside the image to bind on container interfaces. Keep the published host port on loopback. |
| `.cache/studio` and `.cache/models` | Windows launcher runtime and optional local embedding weights. |
| `web/out` | Generated static dashboard served by FastAPI. Rebuild after frontend edits. |

Studio is designed for one trusted user. There is no account login or project-level access control. Keep the server on loopback. Any client with local access to the API can potentially read indexed source. Do not expose it directly to the public internet.

Use trusted checkouts. A temporary clone can contain private files, and abrupt termination can leave checkout data in the data directory. Search metrics store the project label, event type, elapsed time, hit count, and timestamp. They do not store question text or source code. Search terms can still appear in HTTP request URLs.

Keep keys out of source files, Git URLs, screenshots, and commits. The server reads environment variables or values provided by the Ask form. It does not automatically load a `.env` file.

## Testing and benchmarks

From the RepoMind root, use the Python environment containing the Studio dependencies.

```powershell
.\.cache\studio\Scripts\python.exe -m unittest discover -s tests -v
.\.cache\studio\Scripts\python.exe benchmark.py
```

On macOS or Linux with the virtual environment activated:

```bash
python -m unittest discover -s tests -v
python benchmark.py
```

The [test suite](tests/) covers parsing, repeated call sites, recursion, imports, incremental refresh, Git diffs, retrieval, HTTP behavior, and model requests with simulated responses.

### Browser checks

Run these from the repository root after installing the web dependencies. They use Playwright and an installed Chrome browser.

| Command | Prerequisite and scope |
| --- | --- |
| `npm --prefix web test` | Start Studio on port 8780 against RepoMind in local-only mode. Checks search, graph navigation, Git controls, metrics, questions, mobile layout, and invalid URLs. Set `TEST_IMPORT=1` to include a real Flask import. |
| `node web/rag-check.mjs` | Load `Harikowshik/ultimate-rag-engine` on port 8780 in local mode. Checks the expected 16 stages, compression calls, and project answers. |
| `node web/medical-check.mjs` | Load `Harikowshik/AI-Medical-Image` on port 8780. Checks script-level call sites and source navigation. |
| `node web/gemini-check.mjs` | Optional live check. Start Gemini-enabled Studio on port 8782 with RepoMind as the launch project. Sends real project excerpts to Google and may incur charges. |

The two repository-specific checks depend on access to those repositories and their expected source layouts. Changes upstream can require updating their expected symbols or line numbers.

[GitHub Actions](.github/workflows/tests.yml) runs Python tests, the benchmark, a production frontend build, the main Chrome check, and a separate Compose smoke test. Live Gemini credentials are unnecessary for CI.

### Reading the benchmark

[benchmark.py](benchmark.py) runs 12 hand-labeled questions against the RepoMind checkout five times. Each question has one expected symbol. These results came from a local run on [commit 8486f34](https://github.com/Harikowshik/RepoMind/commit/8486f34) with 129 indexed symbols.

| Retrieval mode | Expected symbol first | Expected symbol in top 5 | Mean reciprocal rank | p95 retrieval time |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 2/12 | 11/12 | 0.494 | 5.73 ms |
| BM25 + LSA | 1/12 | 11/12 | 0.422 | 5.94 ms |

Both modes usually surfaced the expected definition within five results, but often placed another symbol first. **Inspect several matches for ambiguous queries.** Mean reciprocal rank rewards earlier positions and assigns zero to a missing result. Timings exclude index construction, network requests, and model generation. The small query set and machine-specific timing make this a regression check, not a general accuracy guarantee.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Cannot connect to Studio | Check the terminal for startup errors and the actual port. Use `127.0.0.1` with that port. A different host can trigger a 403. |
| API works but the dashboard is missing or outdated | Run `.\Studio.ps1 -Build` or rebuild with `npm ci && npm run build` inside `web`. Reload the browser. |
| Import fails or times out | Check Git access, repository spelling, connectivity, and repository size. The local clone timeout is 120 seconds. |
| Project expired | Select an available project in the dropdown or reimport it. Studio may have restarted or evicted a snapshot. |
| Search misses a known file | Check the selected root, **Insights → Skipped files**, and whether the file contains indexable Python definitions. Refresh after editing. |
| Git baseline unavailable | Check that the folder is a Git checkout with commits. A comparison against the parent requires at least two commits. |
| Gemini is unavailable | Verify the selected server, model ID, key, network, and quota. Use local mode while diagnosing. Never paste your key into a bug report. |
| Preview is stale | Ask again after changing the project or refreshing the index. The server rejects changed evidence. |
| Neural mode is slow | Check the initial model download and available memory. Start with the demo or try BM25 first. |

## Known limits

- Source analysis focuses on Python. The README and dependency files supply context, but other programming languages are not mapped into the Python call graph.
- Dynamic imports, reflection, monkey patching, decorators, inheritance, callbacks, and ambiguous assignments can produce missing or inaccurate edges.
- An impact path describes a possible dependency. It does not establish that a particular execution takes that path.
- Large repositories can consume substantial memory, especially when embedding code or displaying every symbol.
- Local summaries and Gemini answers use selected evidence. Check the linked implementation and run tests before relying on a proposed change.
