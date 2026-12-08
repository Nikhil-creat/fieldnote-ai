def rrf(rankings, k=60):
    """Reciprocal Rank Fusion over lists of ids. Returns [(id, score)] best first."""
    scores = {}
    for r in rankings:
        for i, doc in enumerate(r):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + i + 1)
    return sorted(scores.items(), key=lambda x: -x[1])
