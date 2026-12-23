"""Small reproducible smoke benchmark, not a real-world quality estimate."""
from statistics import quantiles
from time import perf_counter
from repomind.index import scan
from repomind.retrieval import Search

cases = {"loyalty discount":"pricing.discount", "subtotal":"pricing.subtotal",
         "delivery":"orders.checkout", "total due":"orders.receipt"}

if __name__ == "__main__":
    items, _ = scan("demo")
    for hybrid in (False,True):
        search = Search(items,hybrid)
        durations, hits = [], []
        for _ in range(25):
            for query, expected in cases.items():
                start = perf_counter()
                results = search(query)
                durations.append(1000*(perf_counter()-start))
                hits.append(expected in results[:1])
        print(search.mode, "top-1", sum(hits)/len(hits),
              "p95 ms",round(quantiles(durations,n=100)[94],3))
