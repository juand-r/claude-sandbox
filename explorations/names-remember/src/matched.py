"""Conditional logistic regression for matched sets, with a bootstrap over sets."""
import numpy as np
from scipy.optimize import minimize


class MatchedSets:
    """y (0/1) and covariates X grouped by set id. The set effects are conditioned away."""

    def __init__(self, y, X, sets):
        y, X, sets = np.asarray(y, int), np.asarray(X, float), np.asarray(sets)
        _, s = np.unique(sets, return_inverse=True)
        order = np.argsort(s, kind="stable")
        y, X, s = y[order], X[order], s[order]
        size = np.bincount(s)
        pos = np.arange(len(s)) - np.repeat(np.cumsum(size) - size, size)
        S, M = len(size), size.max()
        self.X = np.zeros((S, M, X.shape[1]))
        self.on = np.zeros((S, M), bool)
        self.y = np.zeros((S, M), int)
        self.X[s, pos], self.on[s, pos], self.y[s, pos] = X, True, y
        self.k = self.y.sum(1)
        self.informative = (self.k > 0) & (self.k < size)
        self.n_sets = S

    def loglik_by_set(self, beta):
        eta = self.X @ beta
        eta = eta - np.max(np.where(self.on, eta, -np.inf), 1, keepdims=True)
        w = np.where(self.on, np.exp(np.where(self.on, eta, 0)), 0)
        E = np.zeros((self.n_sets, self.k.max() + 1))   # elementary symmetric polynomials
        E[:, 0] = 1
        for j in range(w.shape[1]):
            E[:, 1:] = E[:, 1:] + w[:, [j]] * E[:, :-1]
        ll = (np.where(self.on, eta, 0) * self.y).sum(1) - np.log(E[np.arange(self.n_sets), self.k])
        return np.where(self.informative, ll, 0.0)

    def fit(self, weights=None, start=None):
        w = np.ones(self.n_sets) if weights is None else weights
        x0 = np.zeros(self.X.shape[2]) if start is None else start
        r = minimize(lambda b: -(w * self.loglik_by_set(b)).sum(), x0, method="BFGS")
        return r.x, -r.fun

    def derivatives(self, beta, h=1e-3):
        """Gradient and Hessian of each set's log-likelihood, by central differences."""
        p = len(beta)
        f = lambda *steps: self.loglik_by_set(beta + h * sum(steps))
        e = np.eye(p)
        f0 = f(0 * e[0])
        g, H = np.empty((self.n_sets, p)), np.empty((self.n_sets, p, p))
        for i in range(p):
            up, dn = f(e[i]), f(-e[i])
            g[:, i], H[:, i, i] = (up - dn) / (2 * h), (up - 2 * f0 + dn) / h ** 2
            for j in range(i):
                H[:, i, j] = H[:, j, i] = (f(e[i], e[j]) - f(e[i], -e[j]) - f(-e[i], e[j]) + f(-e[i], -e[j])) / (4 * h * h)
        return g, H

    def bootstrap(self, n=1000, seed=0):
        """Resample sets; each refit is one Newton step from the full-data estimate."""
        rng = np.random.default_rng(seed)
        b0, _ = self.fit()
        g, H = self.derivatives(b0)
        w = rng.multinomial(self.n_sets, np.full(self.n_sets, 1 / self.n_sets), size=n).astype(float)
        G, Hw = w @ g, np.einsum("bs,sij->bij", w, H)
        return b0, b0 - np.linalg.solve(Hw, G[..., None])[..., 0], int(self.informative.sum())


def odds_ratio(y, X, sets, n_boot=1000, seed=0):
    """Odds ratio for the first covariate: estimate, 95% interval, one-sided p (bootstrap share at or below 1)."""
    m = MatchedSets(y, X, sets)
    b0, boot, used = m.bootstrap(n_boot, seed)
    null, ll0 = MatchedSets(y, np.asarray(X, float)[:, 1:], sets).fit() if np.asarray(X).shape[1] > 1 else (None, m.loglik_by_set(np.zeros(1)).sum())
    lr = 2 * (m.fit()[1] - ll0)
    from scipy.stats import chi2
    p = chi2.sf(max(lr, 0), 1) / 2 if b0[0] > 0 else 1 - chi2.sf(max(lr, 0), 1) / 2
    lo, hi = np.percentile(boot[:, 0], [2.5, 97.5])
    return {"or": float(np.exp(b0[0])), "lo": float(np.exp(lo)), "hi": float(np.exp(hi)), "p_one_sided": float(p),
            "sets": m.n_sets, "informative_sets": int(used)}
