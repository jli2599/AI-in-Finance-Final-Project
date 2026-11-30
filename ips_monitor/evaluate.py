"""Score extracted rules against hand-labeled gold rules (exact type + value match)."""


def _key(rule):
    v = rule["value"]
    return (rule["type"], tuple(sorted(v)) if isinstance(v, list) else round(float(v), 6))


def score(predicted, gold):
    p, g = {_key(r) for r in predicted}, {_key(r) for r in gold}
    tp = len(p & g)
    return {"tp": tp, "fp": len(p - g), "fn": len(g - p),
            "precision": tp / len(p) if p else 0.0,
            "recall": tp / len(g) if g else 0.0,
            "missed": sorted(map(str, g - p)), "spurious": sorted(map(str, p - g))}
