# RepoMind
Find a Python definition, read its source and trace which callers could be affected by an edit. Everything runs locally until you explicitly send a question to Gemini.

## Try it in one minute

In the dashboard, paste a trusted Python repository URL such as https://github.com/pallets/flask into **GitHub repository URL** and click **Analyze repository**. Search the imported code or select **Return to local project**. Each tab remembers its selection. The server keeps the three latest temporary checkouts until shutdown. Imports require Git and network access. Projects over 2,000 symbols use BM25 alone.

Use Python 3.12 or newer. No pip installs or database setup.

    python -m repomind demo

Windows PowerShell users can also run `.\Start.ps1` from the repository folder. Open http://127.0.0.1:8765 and search for **loyalty discount**. Select pricing.discount. The impact list walks backwards from the edit through subtotal, checkout and receipt. Click checkout to see where it calls the imported alias calculate.

To explore another local checkout, pass its Python import root. Restart after editing files to rebuild the snapshot. Stop with Ctrl+C.

    python -m repomind /path/to/project --port 8765
    python -m unittest discover -s tests -v

## Optional Gemini answers

In PowerShell 7, enter a model ID supported by your account and type the key at the masked prompt.

    $env:GEMINI_MODEL = Read-Host "Gemini model ID"
    $env:GEMINI_API_KEY = Read-Host "Gemini API key" -MaskInput
    .\Start.ps1

Search first. Expand **Ask Gemini** to review the submitted question and up to four ranked excerpts (2,200 characters each). Send only material you have permission to share. Excerpts can contain secrets. The model may make mistakes, so check its source numbers. API usage may cost money. After stopping, clear the key with `Remove-Item Env:GEMINI_API_KEY`.

## Component guide

| File | Responsibility |
| --- | --- |
| repomind/index.py | Parse top-level functions and classes, resolve simple imports and record call lines |
| repomind/explore.py | BM25 and reverse call traversal |
| repomind/gemini.py | Assemble numbered excerpts and call the model |
| repomind/__main__.py | Serve the local snapshot and validate requests |
| repomind/app.html | Display search, source, impact and preview |

## Limits and roadmap

This prototype is for trusted local folders. It skips hidden directories, common build folders, malformed files and files above 500 KB. It does not apply gitignore rules. Methods have separate entries. Simple self and cls calls resolve within a class. Dynamic calls, shadowing and re-exports can produce missing or incorrect edges. Each caller appears once along a shortest path. Search shows up to 100 matches.


## Explore real changes

From the project root run the following and visit http://127.0.0.1:8765.

    python -m repomind .

Open **Review Git changes** and choose the previous commit to include the latest commit and local edits. HEAD compares local edits only. Select a symbol to follow its callers on the left and callees on the right. Git history shows five file commits. Change analysis uses current line ranges. Deleted definitions and edits outside definitions may be missed. Suggested tests are candidates, not coverage guarantees.

To import a trusted project, use Git with an existing authenticated account for private projects. This fetches up to 50 commits into a new directory. No source is executed by the indexer.

    python -m repomind.import_repo Harikowshik/RepoMind ../repo-example
    python -m repomind ../repo-example

## Optional hybrid retrieval

    python -m pip install -r requirements-hybrid.txt
    python -m repomind . --hybrid
    python benchmark.py

The retrieval module fits a local latent semantic analysis model from the snapshot and combines cosine and BM25 rankings with reciprocal rank fusion. Limited to 2,000 symbols and 4,096 vocabulary terms. The benchmark runs four fixed demo queries 25 times and reports top-1 accuracy and p95 search time, excluding indexing. This is a smoke test. Gemini reference checks only validate source numbers.

## Docker demo

    docker build -t repomind .
    docker run --rm -p 127.0.0.1:8765:8765 repomind

Use the exact loopback URL above. This local tool has no user authentication. Keep the container port private.

## Next milestones

- Incremental indexing and larger labeled evaluation sets
- Gemini review workflows with evidence checks
- Next.js workspace with a full repository graph
