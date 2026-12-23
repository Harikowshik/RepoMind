# RepoMind
Find a Python definition, read its source and trace which callers could be affected by an edit. Everything runs locally until you explicitly send a question to Gemini.

## Try it in one minute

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
| repomind/explore.py | BM25 lexical search and breadth-first traversal of reverse call edges |
| repomind/gemini.py | Assemble numbered excerpts and call the model |
| repomind/__main__.py | Serve the local snapshot and validate requests |
| repomind/app.html | Display search, source, impact and preview |

## Limits and roadmap

This prototype is for trusted local folders. It skips hidden directories, common build folders, malformed files and files above 500 KB. It does not apply gitignore rules. Classes aggregate their methods. Dynamic calls, shadowing and re-exports can produce missing or incorrect edges. Each caller appears once along a shortest path. Search shows up to 100 matches.

Next milestones, each intended as a separate tested change:

1. Resolve methods and package imports against a labeled call graph.
2. Map Git diffs to symbols and suggest affected tests with source evidence.
3. Add interactive graph navigation and commit history.
4. Compare BM25 against hybrid retrieval using Recall@5, citation correctness and p95 latency.
5. Add incremental indexing and a read-only GitHub import option.
