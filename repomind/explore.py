import math
import re
from collections import Counter, defaultdict, deque


def tokens(text):
    return re.findall("[a-z0-9]+", re.sub("([a-z])([A-Z])", r"\1 \2", text).lower())


def rank(items, query):
    if not query.strip():
        return sorted(items)
    docs = {k: Counter(tokens(v.code + (" " + k) * 3)) for k, v in items.items()}
    df = Counter(word for doc in docs.values() for word in doc)
    avg = sum(d.total() for d in docs.values()) / max(len(items), 1)
    scores = Counter()
    for term in set(tokens(query)) - {"what","is","how","the","a","does","in","to","for","of","where"}:
        weight = math.log(1 + (len(items)-df[term]+0.5)/(df[term]+0.5))
        for name, doc in docs.items():
            if freq := doc[term]:
                scores[name] += weight * freq * 2.2 / (freq + 1.2 * (.25 + .75 * doc.total()/avg))
    return [k for k, _ in scores.most_common()]


def impact(items, start):
    callers = defaultdict(list)
    for name, item in items.items():
        for target in item.calls:
            callers[target].append(name)
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        target, depth = queue.popleft()
        for name in callers[target]:
            if name not in seen:
                seen.add(name)
                queue.append((name, depth+1))
                yield dict(name=name, via=target, depth=depth+1, line=items[name].calls[target],
                           lines=items[name].sites.get(target,[items[name].calls[target]]))
