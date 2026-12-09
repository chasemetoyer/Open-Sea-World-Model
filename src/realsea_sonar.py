"""RealSea acoustic observation model (Stage 10.2): model A1, detection level, fitted to real pings.

There is no ground truth for which cells hold a reflector, so A1 is identified from the sonar's own persistence. Over
short windows of consecutive pings (low rotation, so a cell keeps its content), a cell either holds a reflector, and
reports a strong-return event with probability P_D, or it does not, and reports one with probability P_FA. Each
(range bin, configuration group) gets a two-component binomial mixture fitted by EM to the event counts of its cells.
That gives P_D(r), P_FA(r) and the occupancy prior pi(r) per group: the per-cell emission of the world model.

Groups follow the recorded configuration only: sonar mode (750 kHz or 1.2 MHz) and gain (below 80 %, 80-95 %,
95 % and above). A group or range bin with too few windows falls back to its mode-level or pooled estimate.

Model A2 (DECISIONS.md D11), which the world model uses: A1 failed its held-out check (D10), and a diagnostic on the
fitting data located the defects in rate heterogeneity and staleness. A2 gives each cell K = 3 latent classes (empty,
weak, strong), each with its own event rate, fitted the same way (EM on window counts, now a K-component binomial
mixture) per (configuration group, range bin). A1 is the K = 2 case and is kept in the same form, so its numbers replay.

Misspecification checks (reported, never hidden): calibration of the per-cell predictive probabilities on held-out
pings (reliability table and ECE), and the probability integral transform of window counts under the mixture.
"""
import numpy as np

from src import realsea_data as D

GAIN_EDGES = (80.0, 95.0)
WINDOW = 6                      # pings per window (about 0.4 s)
MAX_ROTATION_DEG = 1.0          # windows whose summed |rotation| exceeds this are skipped
MIN_WINDOWS = 200               # per (group, range bin), else fall back
EPS = 1e-4


def gain_group(gain_percent):
    return int(np.searchsorted(GAIN_EDGES, gain_percent, side="right"))


def group_key(mode, gain_percent):
    return f"m{int(mode)}g{gain_group(gain_percent)}"


def windows_counts(events, observed, rotation_deg, window=WINDOW, max_rotation=MAX_ROTATION_DEG):
    """Event counts over non-overlapping windows of consecutive pings: list of (counts (S x R), observed-in-all)."""
    out = []
    for start in range(0, len(events) - window + 1, window):
        rot = rotation_deg[start + 1:start + window]
        if not np.all(np.isfinite(rot)) or np.sum(np.abs(rot)) > max_rotation:
            continue
        out.append((events[start:start + window].sum(0), observed[start:start + window].all(0)))
    return out


def fit_binomial_mixture(counts, n, iterations=200, init=(.05, .6, .2)):
    """EM for pi * Bin(c; n, p_d) + (1 - pi) * Bin(c; n, p_fa) with p_fa < p_d. Returns (p_fa, p_d, pi, loglik)."""
    counts = np.asarray(counts, float)
    if counts.size == 0:
        return np.nan, np.nan, np.nan, np.nan
    hist = np.bincount(counts.astype(int), minlength=n + 1).astype(float)
    c = np.arange(n + 1)
    p_fa, p_d, pi = init
    from math import comb
    binom = np.array([comb(n, k) for k in c], float)
    loglik = -np.inf
    for _ in range(iterations):
        a = pi * binom * p_d ** c * (1 - p_d) ** (n - c)
        b = (1 - pi) * binom * p_fa ** c * (1 - p_fa) ** (n - c)
        total = a + b + 1e-300
        resp = a / total
        new_loglik = float(np.sum(hist * np.log(total)))
        w1 = np.sum(hist * resp)
        w0 = np.sum(hist * (1 - resp))
        pi = np.clip(w1 / hist.sum(), 1e-4, 1 - 1e-4)
        p_d = np.clip(np.sum(hist * resp * c) / max(w1 * n, 1e-9), 1e-3, 1 - 1e-3)
        p_fa = np.clip(np.sum(hist * (1 - resp) * c) / max(w0 * n, 1e-9), 1e-4, 1 - 1e-3)
        if p_fa > p_d:
            p_fa, p_d, pi = p_d, p_fa, 1 - pi
        if abs(new_loglik - loglik) < 1e-8:
            loglik = new_loglik
            break
        loglik = new_loglik
    return float(p_fa), float(p_d), float(pi), float(loglik)


def fit_a1(dive_pings, window=WINDOW):
    """Fit A1 on a list of cached ping dictionaries (training dives). Returns a JSON-able model."""
    by_group = {}
    for pings in dive_pings:
        events, observed = [], []
        for i in range(len(pings["t"])):
            e, o = D.sonar_events(pings["cells"][i], pings["last_bin"][i], pings["p10"][i], pings["gain"][i])
            events.append(e)
            observed.append(o)
        events, observed = np.array(events), np.array(observed)
        groups = np.array([group_key(m, g) for m, g in zip(pings["mode"], pings["gain"])])
        # windows never straddle a configuration change or a gap
        breaks = np.flatnonzero((groups[1:] != groups[:-1]) | (np.diff(pings["t"]) > .25) |
                                (pings["last_bin"][1:] != pings["last_bin"][:-1])) + 1
        for chunk in np.split(np.arange(len(groups)), breaks):
            if len(chunk) < window:
                continue
            for counts, obs in windows_counts(events[chunk], observed[chunk], pings["rotation_deg"][chunk], window):
                store = by_group.setdefault(groups[chunk[0]], [[] for _ in range(D.N_RANGES)])
                for r in range(D.N_RANGES):
                    if obs[:, r].any():
                        store[r].extend(counts[obs[:, r], r].tolist())
    model = {"window": window, "groups": {}, "pooled": {}}
    pooled = [[] for _ in range(D.N_RANGES)]
    for key, store in by_group.items():
        for r in range(D.N_RANGES):
            pooled[r].extend(store[r])
    model["pooled"] = _fit_ranges(pooled, window)
    for key, store in sorted(by_group.items()):
        model["groups"][key] = _fit_ranges(store, window, fallback=model["pooled"])
    return model


def _fit_ranges(store, window, fallback=None):
    out = {"p_fa": [], "p_d": [], "pi": [], "windows": [], "fallback": []}
    for r in range(D.N_RANGES):
        counts = store[r]
        if len(counts) >= MIN_WINDOWS:
            p_fa, p_d, pi, _ = fit_binomial_mixture(counts, window)
            used_fallback = False
        elif fallback is not None:
            p_fa, p_d, pi = fallback["p_fa"][r], fallback["p_d"][r], fallback["pi"][r]
            used_fallback = True
        else:
            p_fa, p_d, pi, used_fallback = np.nan, np.nan, np.nan, True
        out["p_fa"].append(p_fa)
        out["p_d"].append(p_d)
        out["pi"].append(pi)
        out["windows"].append(len(counts))
        out["fallback"].append(used_fallback)
    # fill any missing range bins from the nearest fitted bin
    for key in ("p_fa", "p_d", "pi"):
        values = np.array(out[key], float)
        good = np.flatnonzero(np.isfinite(values))
        if len(good):
            values = np.interp(np.arange(D.N_RANGES), good, values[good])
        out[key] = values.tolist()
    return out


def emission(model, mode, gain_percent):
    """(rates, priors), each K x range bins, for one ping's configuration. Class 0 is the empty class (lowest rate). An
    A1 model is returned in the same form: rates (p_fa, p_d), priors (1 - pi, pi)."""
    group = model["groups"].get(group_key(mode, gain_percent), model["pooled"])
    return class_arrays(model, group)


def class_arrays(model, group):
    if model.get("format") == "classes":
        rates, priors = np.array(group["rates"], float), np.array(group["priors"], float)
    else:
        pi = np.array(group["pi"], float)
        rates, priors = np.array([group["p_fa"], group["p_d"]], float), np.array([1 - pi, pi])
    priors = np.clip(priors, EPS, 1)
    return np.clip(rates, EPS, 1 - EPS), priors / priors.sum(0, keepdims=True)


def base_rate(model, mode, gain_percent):
    rates, priors = emission(model, mode, gain_percent)
    return (rates * priors).sum(0)


# ----------------------------------------------------------------------------- misspecification checks

def reliability(predicted, observed_events, bins=10):
    """Reliability table and expected calibration error of per-cell event probabilities."""
    predicted = np.asarray(predicted, float).ravel()
    observed_events = np.asarray(observed_events, float).ravel()
    edges = np.linspace(0, 1, bins + 1)
    index = np.clip(np.searchsorted(edges, predicted, side="right") - 1, 0, bins - 1)
    table, ece = [], 0.
    for b in range(bins):
        sel = index == b
        if sel.any():
            gap = abs(predicted[sel].mean() - observed_events[sel].mean())
            ece += sel.mean() * gap
            table.append({"bin": b, "n": int(sel.sum()), "predicted": float(predicted[sel].mean()),
                          "observed": float(observed_events[sel].mean())})
    return {"ece": float(ece), "table": table}


def mixture_pit(counts, n, rates, priors, rng):
    """Randomized PIT of window counts under the fitted K-class mixture of one column (uniform if the mixture is
    right). rates, priors: length-K arrays."""
    from math import comb
    c = np.arange(n + 1)
    binom = np.array([comb(n, k) for k in c], float)
    rates, priors = np.asarray(rates, float), np.asarray(priors, float)
    pmf = (priors[:, None] * binom[None, :] * rates[:, None] ** c[None, :] *
           (1 - rates[:, None]) ** (n - c[None, :])).sum(0)
    cdf = np.cumsum(pmf)
    counts = np.asarray(counts, int)
    lower = np.where(counts > 0, cdf[np.maximum(counts - 1, 0)], 0.)
    return lower + rng.random(len(counts)) * pmf[counts]


# ----------------------------------------------------------------------------- model A2: K rate classes (D11)

K_CLASSES = 3
MERGE_RATE = 0.01          # classes whose fitted rates differ by less than this are one class (degenerate EM)


def window_starts(t, heading, keys, window=WINDOW, max_rotation=MAX_ROTATION_DEG, max_gap=.25):
    """ok[i]: observations i .. i+window-1 have no gap over max_gap, a compass range within max_rotation and one value
    of every array in `keys` (configuration group, last bin)."""
    n = len(t)
    ok = np.zeros(n, bool)
    if n < window:
        return ok
    brk = np.diff(t) > max_gap
    for key in keys:
        key = np.asarray(key)
        brk |= key[1:] != key[:-1]
    change = np.r_[0, np.cumsum(brk)]
    view = np.lib.stride_tricks.sliding_window_view(np.asarray(heading, float), window)
    starts = np.arange(n - window + 1)
    ok[starts] = (change[starts + window - 1] == change[starts]) & (np.ptp(view, axis=1) <= max_rotation)
    return ok


def collect(sequences, window):
    """sequences: list of (events N x S x C bool, observed N x S x C bool, ok-to-start N bool, group key array N).
    Non-overlapping windows from index 0 that are ok at their start. Returns per group: the count histogram per column
    (C x window+1) and the transition sums by count (C x window+1 x 4: 00, 01, 10, 11; a diagnostic)."""
    store = {}
    for events, observed, ok, groups in sequences:
        for start in range(0, len(events) - window + 1, window):
            if not ok[start]:
                continue
            sl = slice(start, start + window)
            e, o = events[sl], observed[sl].all(0)
            counts = e.sum(0)
            trans = np.stack([((e[:-1] == a) & (e[1:] == b)).sum(0) for a in (0, 1) for b in (0, 1)], -1)
            entry = store.setdefault(groups[start], {"hist": np.zeros((e.shape[-1], window + 1)),
                                                     "trans": np.zeros((e.shape[-1], window + 1, 4))})
            for col in range(e.shape[-1]):
                sel = o[:, col]
                if sel.any():
                    np.add.at(entry["hist"][col], counts[sel, col], 1)
                    np.add.at(entry["trans"][col], counts[sel, col], trans[sel, col])
    return store


def empty_entry(columns, window):
    return {"hist": np.zeros((columns, window + 1)), "trans": np.zeros((columns, window + 1, 4))}


def em_mixture(hist, n, k, iterations=300):
    """EM for a K-component binomial mixture on a count histogram (0..n). Returns (rates, priors), sorted by rate."""
    from math import comb
    c = np.arange(n + 1)
    binom = np.array([comb(n, j) for j in c], float)
    total = hist.sum()
    if total == 0:
        return None, None
    rates = np.quantile(np.repeat(c, hist.astype(int)) / n, np.linspace(.1, .9, k)) * .9 + .05
    rates = np.clip(np.sort(rates + np.linspace(0, .01, k)), .005, .995)
    priors = np.full(k, 1 / k)
    for _ in range(iterations):
        like = priors[:, None] * binom[None, :] * rates[:, None] ** c[None, :] * (1 - rates[:, None]) ** (n - c[None, :])
        resp = like / (like.sum(0, keepdims=True) + 1e-300)
        weights = (resp * hist[None, :]).sum(1)
        new_rates = np.clip((resp * hist[None, :] * c[None, :]).sum(1) / np.maximum(weights * n, 1e-9), 1e-3, 1 - 1e-3)
        new_priors = np.clip(weights / total, 1e-5, 1)
        if np.max(np.abs(new_rates - rates)) < 1e-7:
            rates, priors = new_rates, new_priors / new_priors.sum()
            break
        rates, priors = new_rates, new_priors / new_priors.sum()
    order = np.argsort(rates)
    return rates[order], priors[order]


def responsibilities(rates, priors, n):
    c = np.arange(n + 1)
    like = priors[:, None] * rates[:, None] ** c[None, :] * (1 - rates[:, None]) ** (n - c[None, :])
    return like / like.sum(0, keepdims=True)


def merge_degenerate(rates, priors, tol=MERGE_RATE):
    """Classes whose rates differ from the next-lower class's by less than tol are the same class (EM splits one class
    in two where a column has only two): their prior mass moves down, which changes the fitted mixture by less than tol
    in rate, so class 0 stays 'empty' and every class above it is 'non-empty'."""
    rates, priors = rates.copy(), priors.copy()
    for j in range(1, len(rates)):
        if abs(rates[j] - rates[j - 1]) < tol and priors[j] > 0:
            target = j - 1
            while target > 0 and priors[target] == 0:
                target -= 1
            priors[target] += priors[j]
            priors[j] = 0.0
    return rates, priors


def fit_classes(entry, window, k, min_windows=MIN_WINDOWS, fallback=None):
    """Per column: rates (k), priors (k) and, as a diagnostic, the per-class lag-1 autocorrelation lam (k)."""
    cols = entry["hist"].shape[0]
    out = {"rates": np.zeros((k, cols)), "priors": np.zeros((k, cols)), "lam": np.zeros((k, cols)),
           "windows": entry["hist"].sum(1).astype(int), "fallback": np.zeros(cols, bool), "merged": np.zeros(cols, bool)}
    for col in range(cols):
        hist = entry["hist"][col]
        if hist.sum() < min_windows and fallback is not None:
            for key in ("rates", "priors", "lam"):
                out[key][:, col] = fallback[key][:, col]
            out["fallback"][col] = True
            continue
        rates, priors = em_mixture(hist, window, k)
        if rates is None:
            rates, priors = np.linspace(.05, .6, k), np.full(k, 1 / k)
        resp = responsibilities(rates, priors, window)
        t = entry["trans"][col]
        lam = []
        for j in range(k):
            w = resp[j][:, None] * t
            a1 = w[:, 3].sum() / max(w[:, 2].sum() + w[:, 3].sum(), 1e-9)
            a0 = w[:, 1].sum() / max(w[:, 0].sum() + w[:, 1].sum(), 1e-9)
            lam.append(np.clip(a1 - a0, 0, .995))
        merged_rates, merged_priors = merge_degenerate(rates, priors)
        out["merged"][col] = bool(np.any(merged_priors != priors))
        out["rates"][:, col], out["priors"][:, col], out["lam"][:, col] = merged_rates, merged_priors, lam
    return out


def _jsonable(fitted):
    return {key: np.asarray(v).tolist() for key, v in fitted.items()}


def fit_a2(sequences, k=K_CLASSES, window=WINDOW):
    """Fit A2 on sonar sequences (see collect): per configuration group and range bin, K class rates and priors; groups
    and bins with fewer than MIN_WINDOWS windows take the pooled fit."""
    store = collect(sequences, window)
    pooled_entry = empty_entry(D.N_RANGES, window)
    for v in store.values():
        pooled_entry["hist"] = pooled_entry["hist"] + v["hist"]
        pooled_entry["trans"] = pooled_entry["trans"] + v["trans"]
    pooled = fit_classes(pooled_entry, window, k)
    groups = {g: _jsonable(fit_classes(v, window, k, fallback=pooled)) for g, v in sorted(store.items())}
    return {"format": "classes", "K": k, "window": window, "pooled": _jsonable(pooled), "groups": groups}
