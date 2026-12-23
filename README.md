# RepoMind
[![RepoMind tests](https://github.com/Harikowshik/RepoMind/actions/workflows/tests.yml/badge.svg)](https://github.com/Harikowshik/RepoMind/actions/workflows/tests.yml)

Explore a Python repository, follow calls between functions and identify tests that might be affected by an edit. RepoMind works locally without an AI key. Optionally send selected excerpts to Gemini for an explanation and a second review.

## Start on Windows

Use PowerShell in this folder with Python 3.12, Git, Node.js 24 or 26 and npm installed. The first launch installs dependencies and builds the frontend.

    .\Studio.ps1

Open [RepoMind Studio](http://127.0.0.1:8780). Stop a foreground server with Ctrl+C. Use `-Build` after updating dependencies or editing the frontend.

| Goal | PowerShell |
| --- | --- |
| Explore a local checkout | `.\Studio.ps1 -Root ..\my-project` |
| Try the four-symbol example | `.\Studio.ps1 -Root demo -Port 8781` |
| Combine BM25 and latent semantic analysis | `.\Studio.ps1 -Hybrid` |
| Use local BGE embeddings and Qdrant | `.\Studio.ps1 -Neural` |
| Enter Gemini model ID and masked key | `.\Studio.ps1 -Gemini` |
| Build and launch again | `.\Studio.ps1 -Build` |

The neural option downloads model weights on first use. Model files are cached under .cache/models. Qdrant uses in-memory collections. LSA falls back to lexical search above 2,000 symbols. For CPU use, start with a small project.

## Start on Linux or macOS

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements-studio.txt
    (cd web && npm ci && npm run build)
    python -m repomind.studio .

Install requirements-services.txt for neural or distributed mode. The original lightweight dashboard remains available through `python -m repomind demo` on port 8765.

## Five-minute tour

For script-based apps, look for the `<module>` symbol. It represents top-level code, including branches. Function and class bodies appear separately. A call link connects a caller and target, while call sites count individual occurrences. In Change impact, click a line number to jump to the caller. Select **Project** to inspect external import counts, Streamlit calls in source order, root requirements and a plain-text README preview. Reimporting an existing GitHub repository replaces its snapshot after a successful download.

1. In **Explorer**, paste https://github.com/pallets/flask into **GitHub repository URL**. Click **Analyze repository**. Switch back using the header dropdown. Git uses existing credentials for authorized private repositories.
2. Search for **Flask** and select the class. Click a method or caller to open its source. Use **Graph** to switch from direct calls to the whole repository. Filter by module name and click a node.
3. In **Changes**, compare the working tree with HEAD or its parent. The refresh icon reparses changed local files. Reimport a GitHub link to fetch newer remote commits.
4. Open **Insights** to see retrieval p95 and nonempty result rate over up to 500 submitted searches. A match is not a correctness judgment.
5. Open **Ask** and choose **Gemini** if it is not already selected. If needed, enter your model ID and key in **Gemini settings**. Choose a suggested question or write your own. Press **Ask Gemini** or Enter for a detailed answer with source links. Shift+Enter inserts a newline. **Preview sources** lets you inspect the question and excerpts first. Google receives two requests, with the second reviewing the draft. Both may incur charges. Depending on the question, context includes relevant indexed file paths, README excerpts, imports, source code, call relationships and the previous question for short follow-ups. Credentials entered in the form clear when you leave Ask. If a request fails, select **Show local answer** for the retrieved evidence or switch to **Local only**. The last ten answers stay in the tab until you clear them, switch projects or reload.

## How it works

**Graph** opens on connected files, centered on the file calling the most other files. Click another file to recenter. Lines group connections in both directions. Choose **Direct connections** for the selected definition or **Whole repository** for all symbols.

In **Graph → Call order**, choose a caller to see each resolved call in source order. Select a line to inspect the call site or a method to open the implementation. This is a static view. It does not simulate conditions, loops, callbacks or runtime dispatch.

The index resolves named imports through re-exports, nested functions, direct local constructor assignments and fields initialized in `__init__`. Ambiguous assignments can leave methods unresolved. To check the example pipeline, load Harikowshik/ultimate-rag-engine in Studio and run `node web/rag-check.mjs` from the repository root.

| Layer | Files | Responsibility |
| --- | --- | --- |
| Dashboard | web/app | Next.js static export, React Flow graph, source view and per-tab selection |
| Server | repomind/studio.py | FastAPI, import queue, project snapshots, source preview checks |
| Index | index.py, explore.py | Python AST, file hashes, reverse edges and breadth-first traversal |
| Git | import_repo.py, history.py | Shallow checkout, changed line ranges and file history |
| Retrieval | retrieval.py, vector.py | BM25, optional LSA or FastEmbed BGE with reciprocal rank fusion |
| Review | workflow.py, gemini.py | LangGraph retrieval, dependency analysis, answer, second review and citation checks |
| Operations | jobs.py, metrics.py | Local executor and SQLite or Celery, Redis and PostgreSQL |

## Verify

    python -m unittest discover -s tests -v
    python benchmark.py

Use the same Python environment as Studio. On Windows substitute `.cache\studio\Scripts\python.exe` for python. With Studio running on port 8780 against this repository and Chrome installed, run `npm test` in web. Set TEST_IMPORT=1 to include a real Flask checkout.

The benchmark labels 12 questions against this repository with one expected symbol each. Five passes measure warm retrieval latency. In a local run BM25 put 12/12 targets in the first five positions and BM25 + LSA put 11/12 there. Both ranked 7/12 first. This is a smoke test on hand-picked queries, not a general accuracy claim.

## Container deployment

For a single local container with SQLite and the demo project:

    docker build -t repomind .
    docker run --rm -p 127.0.0.1:8780:8780 repomind

For the worker stack, set POSTGRES_PASSWORD to a random alphanumeric password in your environment, then run:

    docker compose up --build
    docker compose down

Compose keeps Redis and PostgreSQL on the private network. The worker and API share a volume for checkouts and parsed symbols. No public hosting is configured. The server is for a single trusted user on loopback and has no account authentication. Do not expose it to a public network.

## Boundaries

- Indexes Python definitions only. Static analysis can miss dynamic dispatch, decorators, deleted definitions and complex aliases. Suggested tests are candidates, not a coverage guarantee.
- Choose trusted repositories. Git downloads up to 50 commits and does not initialize submodules. Folders in .gitignore are not automatically excluded. Review snippets for private material.
- The Studio retains the local snapshot and up to four imported snapshots. Imports use temporary directories. Abrupt termination can leave files in .repomind. Metrics persist locally by project label, without query or source text.
- Gemini needs GEMINI_MODEL and GEMINI_API_KEY. Never commit a key. Source fingerprints prevent submitting stale excerpts. Reference bounds and model review cannot establish that a claim is true.
- Large repositories may require substantial memory and time, particularly with neural indexing or the whole graph.
