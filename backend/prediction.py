from .analytics import *
from hashlib import sha256
import json


def metrics(y, pred):
    if not len(y):
        return dict(n=0, mae=None, rmse=None, r2=None)
    a = np.array(y)
    e = a - np.array(pred)
    return dict(
        n=len(y),
        mae=float(abs(e).mean()),
        rmse=float(np.sqrt((e**2).mean())),
        r2=(
            float(1 - (e**2).sum() / ((a - a.mean()) ** 2).sum())
            if len(a) > 1 and np.ptp(a) > 0
            else None
        ),
    )


def infer(model, x):
    if "trees" in model:
        samples = np.asarray(x, dtype=np.float32)
        results = []
        for sample in np.atleast_2d(samples):
            estimates = []
            for feature, threshold, left, right, values in model["trees"]:
                index = 0
                while left[index] != -1:
                    index = (
                        left[index]
                        if float(sample[feature[index]]) <= threshold[index]
                        else right[index]
                    )
                estimates.append(values[index])
            results.append(mean(estimates))
        return results[0] if samples.ndim == 1 else np.asarray(results)
    return np.clip(np.asarray(x) @ model["coefficients"] + model["intercept"], 0, 100)


def triples(rows):
    examples = []
    for sid, student in groups(rows, "reg").items():
        for v in groups(student, "sub").values():
            ordered = sorted(v, key=lambda r: r["exam"])
            for a, b, c in zip(ordered, ordered[1:], ordered[2:]):
                if any(not r["date"] or r["percent"] is None for r in (a, b, c)):
                    continue
                if (
                    a["date"] < b["date"] < c["date"]
                    and a["exam"] + 2 == b["exam"] + 1 == c["exam"]
                ):
                    examples.append(
                        (c["date"], sid, a["percent"], b["percent"], c["percent"])
                    )
    return sorted(examples)


def train(rows, incumbent=None):
    from sklearn.linear_model import LinearRegression, Ridge

    data = triples(rows)
    if len(data) < 80:
        raise ValueError("Need 80 dated consecutive result triples")
    cutoff = data[int(0.75 * len(data))][0]
    test = [r for r in data if r[0] >= cutoff]
    held = {r[1] for r in test}
    fit = [r for r in data if r[0] < cutoff and r[1] not in held]
    if (
        len(fit) < 50
        or len(test) < 20
        or len(held) < 10
        or len({r[1] for r in fit}) < 20
    ):
        raise ValueError(
            "Need 50 earlier triples from 20 other students and 20 later triples from 10 held-out students"
        )
    fingerprint = sha256(json.dumps(data).encode()).hexdigest()
    if incumbent and incumbent["cutoff"] >= cutoff:
        raise ValueError("Wait for a later validation cohort")

    def arrays(d):
        a = np.array([r[2:] for r in d])
        return a[:, :2], a[:, 2]

    x, y = arrays(fit)
    xt, yt = arrays(test)
    scores = {"last": metrics(yt, xt[:, 1]), "mean": metrics(yt, xt.mean(axis=1))}
    if incumbent:
        if set(incumbent["seen"]) & {sha256(s.encode()).hexdigest() for s in held}:
            raise ValueError("Validation cohort overlaps prior model data")
        scores["incumbent"] = metrics(yt, infer(incumbent, xt))
    best = min(m["mae"] for m in scores.values())
    import io, joblib, base64

    options = {}
    fitted = {}
    for label, estimator in [
        ("Linear", LinearRegression()),
        ("Ridge", Ridge(alpha=100)),
    ]:
        estimator.fit(x, y)
        fitted[label] = estimator
        options[label] = dict(
            coefficients=estimator.coef_.tolist(), intercept=float(estimator.intercept_)
        )
        scores[label] = metrics(yt, infer(options[label], xt))
    if len(fit) >= 250 and len({r[1] for r in fit}) >= 50:
        from sklearn.ensemble import RandomForestRegressor

        forest = RandomForestRegressor(
            n_estimators=50, max_depth=6, min_samples_leaf=5, random_state=0
        ).fit(x, y)
        fitted["Random Forest"] = forest
        trees = []
        for tree in forest.estimators_:
            t = tree.tree_
            trees.append(
                [
                    arr.tolist()
                    for arr in (
                        t.feature,
                        t.threshold,
                        t.children_left,
                        t.children_right,
                        t.value[:, 0, 0],
                    )
                ]
            )
        options["Random Forest"] = dict(
            trees=trees, importance=forest.feature_importances_.tolist()
        )
        scores["Random Forest"] = metrics(yt, infer(options["Random Forest"], xt))
    name = min(options, key=lambda k: scores[k]["mae"])
    artifact = io.BytesIO()
    joblib.dump(fitted[name], artifact, compress=3)
    return dict(
        **options[name],
        artifact=base64.b64encode(artifact.getvalue()).decode("ascii"),
        name=name,
        cutoff=cutoff,
        through=data[-1][0],
        dataset=fingerprint,
        seen=sorted({sha256(r[1].encode()).hexdigest() for r in data}),
        training=len(fit),
        validation=len(test),
        scores=scores,
        promoted=scores[name]["mae"] + 0.1 < best,
    )


def estimate(rows, p, model=None):
    v = sorted(rows, key=lambda r: r["exam"])
    if len(v) < 2:
        return None
    a, b = v[-2:]
    x, y = a["percent"], b["percent"]
    if x is None or y is None or a["exam"] + 1 != b["exam"] or b["exam"] >= 50:
        return None
    n = b["exam"] + 1
    maximum = p["maxima"][n - 1] if n <= len(p["maxima"]) else None
    learned = model and b["date"] and b["date"] >= model.info["through"]
    if learned:
        info = model.info
        value = float(infer(info, [x, y]))
        method = info["name"]
        if method == "Random Forest":
            formula = f"Mean of {len(info['trees'])} trees on {x:.2f}% and {y:.2f}%. Training feature weights {info['importance'][0]:.2f}, {info['importance'][1]:.2f}"
        else:
            formula = f"{info['intercept']:.4g} + {info['coefficients'][0]:.4g} × {x:.2f} + {info['coefficients'][1]:.4g} × {y:.2f}"
        limit = "Held-out class data only. Future cohorts can differ. No calibrated interval."
    else:
        value = min(100, max(0, y + p["damping"] * (y - x)))
        method = "Preliminary statistical estimate"
        formula = f"{y:.2f} + {p['damping']} × ({y:.2f} − {x:.2f})"
        limit = "Low evidence. Two exams cannot establish reliable accuracy. Damping is a heuristic."
    return dict(
        exam=n,
        percentage=value,
        maximum=maximum,
        marks=value * maximum / 100 if maximum else None,
        baseline=y,
        historicalAverage=avg(r["percent"] for r in v),
        historicalTrend=avg(change([a, b]) for a, b in zip(v, v[1:])),
        policy=p,
        latest=y,
        latestMarks=b.get("score"),
        trend=y - x,
        sufficiency="Validated cohort" if learned else "Limited evidence",
        method=method,
        version=model.id if learned else None,
        formula=formula,
        limit=limit,
        evidence=[x, y],
    )
