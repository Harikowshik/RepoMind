"""Repeatable smoke test. Labels are hand-picked and not a held-out dataset."""
from statistics import quantiles, mean
from time import perf_counter
from repomind.index import scan
from repomind.retrieval import Search

CASES = [
    ("clone command", "repomind.import_repo.clone_command"),
    ("git working tree changes", "repomind.history.changes"),
    ("recent history","repomind.history.history"),
    ("citation status","repomind.gemini.citation_status"),
    ("numbered context","repomind.gemini.context"),
    ("parse python source","repomind.index.scan"),
    ("dependency impact","repomind.explore.impact"),
    ("normalize tokens","repomind.explore.tokens"),
    ("rank results","repomind.explore.rank"),
    ("retrieve evidence","repomind.workflow.review"),
    ("fingerprint","repomind.studio.fingerprint"),
    ("checkout","repomind.jobs.checkout"),
]


def evaluate(search, repeats=5):
    durations, ranks = [], []
    for _ in range(repeats):
        for query, expected in CASES:
            start = perf_counter()
            results = search(query)
            durations.append(1000*(perf_counter()-start))
            ranks.append(results.index(expected)+1 if expected in results else 0)
    return {
        "top1":round(mean(r==1 for r in ranks),3),
        "recall5":round(mean(0<r<=5 for r in ranks),3),
        "mrr":round(mean(1/r if r else 0 for r in ranks),3),
        "p95_ms":round(quantiles(durations,n=100)[94],2),
    }


if __name__ == "__main__":
    items,_ = scan(".")
    assert all(symbol in items for _,symbol in CASES)
    for hybrid in (False,True):
        search = Search(items,hybrid)
        print(search.mode, evaluate(search))
