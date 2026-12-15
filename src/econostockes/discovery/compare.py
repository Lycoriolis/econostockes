"""Stage 4 whole-model comparison: ABC-SMC with model choice in NumPy/SciPy (design §6 Stage 4,
ruling R7). sbi/torch are not used.

Models. A model is either
- `SimulatorModel(name, prior, simulate)`: a few parameters with an independent prior
  (`Prior`, scipy frozen univariate distributions) and `simulate(theta (n, p), rng)` returning
  n data sets (for instance (n, T, 8) inflows); or
- `BankModel(name, summaries)`: a fixed bank of summary vectors (n_bank, K), such as the agent
  model M4's prior-predictive runs, with nothing fitted. Drawing from it is drawing a bank row
  uniformly at random.
The summary function and its weights are arguments (Stage 0 freezes them): every simulated data
set goes through `summary`, the observed data too; bank rows must already be summaries made by
the same function. The discrepancy is the weighted Euclidean distance
d = sqrt(sum_k w_k (s_k - s_obs,k)^2) (`weighted_distance`); a non-finite summary (failed
rollout) has d = inf and is rejected. `scale_weights` gives 1/MAD^2 weights from a pilot
(the sd where the MAD is 0).

Algorithm (Toni et al. 2009; Beaumont et al. 2009; adaptive tolerance as in Del Moral et al.
2012). Generation 0 is rejection ABC from the prior at tolerance eps_0 (inf for the adaptive
schedule). In generation t >= 1:
1. a model m is drawn from its prior probability pi(m) (the model kernel is the model prior, so
   no model can die for good);
2. if m has particles in generation t-1, theta is drawn from them by weight and moved by a
   Gaussian kernel with covariance `kernel_scale` x their weighted covariance (Beaumont: 2);
   proposals outside the prior support are redrawn. With no particles (or a bank model), theta
   comes from the prior;
3. the model simulates, and the particle is accepted when d <= eps_t;
4. its weight is pi(theta | m) / g_m(theta), g_m the kernel mixture density over m's previous
   particles (1 for a prior draw).
Proposals go in batches until `n_particles` are accepted. eps_t is either the given `schedule`
or the weighted `quantile` of the previous generation's distances. The run stops after
`n_generations`, when eps stops decreasing, when the acceptance rate falls below
`min_acceptance`, or when the next generation would exceed `max_simulations` (that generation is
then dropped).

Model probabilities. P_t(m) = sum of the weights of m's particles / sum of all weights. Since
the number of proposals of m is proportional to pi(m), P_t(m) is proportional to
pi(m) Pr(d <= eps_t | m), the ABC evidence at eps_t. Bayes factors divide out the model prior.
Caveat (Robert et al. 2011): ABC model probabilities converge to the true ones only if the
summaries are sufficient for the model choice; with insufficient summaries they rank how well
each model reproduces the summaries.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import numpy as np
from scipy import linalg, special, stats

__all__ = ["ABCResult", "BankModel", "Generation", "Prior", "SimulatorModel", "abc_smc",
           "posterior_predictive", "scale_weights", "weighted_distance"]


@dataclass(frozen=True, eq=False)
class Prior:
    """Independent prior: one scipy frozen univariate distribution per named parameter."""

    names: tuple
    dists: tuple

    def __post_init__(self):
        if len(self.names) != len(self.dists):
            raise ValueError("one distribution per parameter name")
        for d in self.dists:
            if not np.isfinite(d.var()):
                raise ValueError("prior distributions need a finite variance")

    @property
    def dim(self) -> int:
        return len(self.names)

    def sample(self, n: int, rng: np.random.Generator) -> np.ndarray:
        if self.dim == 0:
            return np.empty((n, 0))
        return np.column_stack([d.rvs(size=n, random_state=rng) for d in self.dists])

    def logpdf(self, theta: np.ndarray) -> np.ndarray:
        theta = np.atleast_2d(theta)
        out = np.zeros(len(theta))
        for j, d in enumerate(self.dists):
            out += d.logpdf(theta[:, j])
        return out

    def variances(self) -> np.ndarray:
        return np.array([d.var() for d in self.dists])


@dataclass(frozen=True, eq=False)
class SimulatorModel:
    """A model with a few parameters: simulate(theta (n, p), rng) -> n data sets."""

    name: str
    prior: Prior
    simulate: Callable[[np.ndarray, np.random.Generator], np.ndarray]


@dataclass(frozen=True, eq=False)
class BankModel:
    """A model given only as a fixed bank of summary vectors (n_bank, K); nothing is fitted."""

    name: str
    summaries: np.ndarray


Model = SimulatorModel | BankModel


@dataclass(frozen=True, eq=False)
class Generation:
    """One population: particles of every model, weights normalised over all particles."""

    epsilon: float
    model_index: np.ndarray          # (n,) index into the model list
    theta: list                      # per model, (n_m, p_m) parameters of its particles
    weights: np.ndarray              # (n,) normalised importance weights
    distances: np.ndarray            # (n,)
    model_probabilities: dict
    n_simulations: int
    n_nonfinite: int
    acceptance_rate: float
    ess: float


@dataclass(frozen=True, eq=False)
class ABCResult:
    model_names: list
    model_prior: dict
    observed_summary: np.ndarray
    summary_weights: np.ndarray
    summary: Callable
    generations: list = field(default_factory=list)
    stop_reason: str = ""

    @property
    def final(self) -> Generation:
        return self.generations[-1]

    @property
    def epsilons(self) -> list:
        return [g.epsilon for g in self.generations]

    @property
    def model_probabilities(self) -> dict:
        return self.final.model_probabilities

    @property
    def n_simulations(self) -> int:
        return sum(g.n_simulations for g in self.generations)

    def posterior(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        """(theta (n_m, p), weights summing to 1) of model `name` in the final generation."""
        k = self.model_names.index(name)
        g = self.final
        w = g.weights[g.model_index == k]
        return g.theta[k], (w / w.sum() if w.sum() > 0 else w)

    def bayes_factor(self, a: str, b: str) -> float:
        """Posterior odds of a over b divided by their prior odds."""
        p = self.model_probabilities
        return (p[a] / p[b]) / (self.model_prior[a] / self.model_prior[b])


def weighted_distance(summaries: np.ndarray, observed: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """sqrt(sum_k w_k (s_k - o_k)^2) per row; inf for a row with a non-finite summary."""
    s = np.atleast_2d(np.asarray(summaries, dtype=float))
    d = np.sqrt((weights * (s - observed) ** 2).sum(axis=1))
    return np.where(np.isfinite(s).all(axis=1), d, np.inf)


def scale_weights(pilot: np.ndarray) -> np.ndarray:
    """1 / scale^2 per summary over a pilot sample; scale = MAD (normal-consistent).

    A summary with a point mass holding more than half the pilot (the AR(2) and DMD angles are
    exactly 0 for every real root) has MAD = 0; its scale falls back to the standard deviation.
    A summary that is constant in the pilot raises ValueError.
    """
    pilot = np.asarray(pilot, dtype=float)
    if pilot.ndim != 2 or not np.isfinite(pilot).all():
        raise ValueError("pilot summaries must be a finite (n, K) array (drop failed rollouts)")
    scale = stats.median_abs_deviation(pilot, axis=0, scale="normal")
    scale = np.where(scale > 0, scale, pilot.std(axis=0, ddof=1))
    if np.any(scale <= 0):
        raise ValueError("a summary is constant in the pilot; drop it or weight it 0")
    return 1.0 / scale**2


def _weighted_quantile(x: np.ndarray, w: np.ndarray, q: float) -> float:
    order = np.argsort(x)
    cw = np.cumsum(w[order])
    return float(x[order][np.searchsorted(cw, q * cw[-1])])


def _check_inputs(models, observed_summary, weights, model_prior):
    names = [m.name for m in models]
    if not models or len(set(names)) != len(names):
        raise ValueError("model names must be unique (and at least one model given)")
    if not np.isfinite(observed_summary).all() or observed_summary.ndim != 1:
        raise ValueError("the observed summary must be a finite vector")
    K = len(observed_summary)
    if weights.shape != (K,) or not np.isfinite(weights).all() or np.any(weights < 0) \
            or not np.any(weights > 0):
        raise ValueError(f"weights must be {K} finite non-negative values, not all 0")
    for m in models:
        if isinstance(m, BankModel):
            if m.summaries.ndim != 2 or m.summaries.shape[1] != K or len(m.summaries) == 0:
                raise ValueError(f"bank {m.name} must be (n_bank, {K}) summaries")
        elif not isinstance(m, SimulatorModel):
            raise ValueError("models are SimulatorModel or BankModel")
    prior = np.full(len(models), 1 / len(models)) if model_prior is None \
        else np.asarray(model_prior, dtype=float)
    if prior.shape != (len(models),) or np.any(prior <= 0) or abs(prior.sum() - 1) > 1e-12:
        raise ValueError("model_prior must give each model a positive probability, summing to 1")
    return names, prior


class _Kernel:
    """Gaussian perturbation of one model's previous particles; log mixture density log g_m.

    A degenerate population (fewer than 2 particles, or a singular covariance) gets 1e-6 of the
    prior variances added to the kernel covariance, a numerical floor only.
    """

    def __init__(self, theta, w, prior: Prior, scale: float):
        self.theta, self.w = theta, w / w.sum()
        p = theta.shape[1]
        cov = np.zeros((p, p))
        if len(theta) >= 2:
            mean = self.w @ theta
            cov = (self.w[:, None] * (theta - mean)).T @ (theta - mean)
        cov = scale * cov
        if np.linalg.eigvalsh(cov).min() <= 1e-12 * prior.variances().max():
            cov = cov + np.diag(1e-6 * prior.variances())
        self.chol = np.linalg.cholesky(cov)
        self.log_norm = -np.log(np.diag(self.chol)).sum() - 0.5 * p * np.log(2 * np.pi)

    def propose(self, n, rng):
        idx = rng.choice(len(self.theta), size=n, p=self.w)
        return self.theta[idx] + rng.standard_normal((n, self.theta.shape[1])) @ self.chol.T

    def log_density(self, x):
        """log sum_j w_j N(x; theta_j, cov) for each row of x."""
        out = np.empty(len(x))
        for lo in range(0, len(x), 256):                       # bounded memory
            diff = x[lo:lo + 256, None, :] - self.theta[None, :, :]
            white = linalg.solve_triangular(self.chol, diff.reshape(-1, diff.shape[2]).T,
                                            lower=True)
            logpdf = self.log_norm - 0.5 * (white**2).sum(axis=0).reshape(diff.shape[:2])
            out[lo:lo + 256] = special.logsumexp(logpdf + np.log(self.w), axis=1)
        return out


def _propose(model, kernel, n, rng):
    """n parameter proposals inside the prior support."""
    if isinstance(model, BankModel) or model.prior.dim == 0:
        return np.empty((n, 0))
    if kernel is None:
        return model.prior.sample(n, rng)
    out = np.empty((0, model.prior.dim))
    while len(out) < n:
        cand = kernel.propose(n, rng)
        out = np.vstack([out, cand[np.isfinite(model.prior.logpdf(cand))]])
    return out[:n]


def _log_weight(model, kernel, theta):
    """log pi(theta | m) - log g_m(theta); 0 for prior draws and parameter-free models."""
    if kernel is None or isinstance(model, BankModel) or model.prior.dim == 0:
        return np.zeros(len(theta))
    return model.prior.logpdf(theta) - kernel.log_density(theta)


def _simulate(model, theta, summary, rng):
    if isinstance(model, BankModel):
        return model.summaries[rng.integers(len(model.summaries), size=len(theta))]
    data = model.simulate(theta, rng)
    s = np.asarray(summary(data), dtype=float)
    return s.reshape(len(theta), -1)


def _generation(models, prior, kernels, epsilon, n_particles, batch_size, summary,
                observed, weights, rng, budget):
    """Accept n_particles at epsilon; None if the simulation budget runs out first."""
    M = len(models)
    acc_m, acc_th, acc_lw, acc_d = [], [[] for _ in range(M)], [], []
    n_sim = n_nonfinite = n_acc = 0
    while n_acc < n_particles:
        if n_sim + batch_size > budget:
            return None
        counts = rng.multinomial(batch_size, prior)
        n_sim += batch_size
        for k, model in enumerate(models):
            if counts[k] == 0:
                continue
            theta = _propose(model, kernels[k], counts[k], rng)
            s = _simulate(model, theta, summary, rng)
            d = weighted_distance(s, observed, weights)
            n_nonfinite += int((~np.isfinite(s).all(axis=1)).sum())
            ok = d <= epsilon
            acc_m.append(np.full(ok.sum(), k))
            acc_th[k].append(theta[ok])
            acc_lw.append(_log_weight(model, kernels[k], theta[ok]))
            acc_d.append(d[ok])
            n_acc += int(ok.sum())
    # keep the first n_particles accepted, in proposal order (proposals are iid)
    m_idx = np.concatenate(acc_m)[:n_particles]
    logw = np.concatenate(acc_lw)[:n_particles]
    dist = np.concatenate(acc_d)[:n_particles]
    order_th = []
    for k in range(M):
        th = np.vstack(acc_th[k]) if acc_th[k] else np.empty((0, _dim(models[k])))
        order_th.append(th[:int((m_idx == k).sum())])
    w = np.exp(logw - logw.max())
    w /= w.sum()
    probs = {models[k].name: float(w[m_idx == k].sum()) for k in range(M)}
    return Generation(epsilon=float(epsilon), model_index=m_idx, theta=order_th, weights=w,
                      distances=dist, model_probabilities=probs, n_simulations=n_sim,
                      n_nonfinite=n_nonfinite, acceptance_rate=n_acc / n_sim,
                      ess=float(1 / (w**2).sum()))


def _dim(model) -> int:
    return 0 if isinstance(model, BankModel) else model.prior.dim


def abc_smc(models: Sequence[Model], observed, *, summary: Callable[[np.ndarray], np.ndarray],
            weights, n_particles: int, rng: np.random.Generator, n_generations: int | None = None,
            schedule: Sequence[float] | None = None, quantile: float = 0.5,
            model_prior: Sequence[float] | None = None, kernel_scale: float = 2.0,
            min_acceptance: float = 0.0, batch_size: int | None = None,
            max_simulations: int | None = None) -> ABCResult:
    """ABC-SMC over models and their parameters; see the module docstring.

    observed: the observed data (passed through `summary`). Give either `schedule` (eps_0 >
    eps_1 > ..., frozen in Stage 0) or `n_generations` (adaptive, eps_0 = inf, then the weighted
    `quantile` of the previous distances).
    """
    observed_summary = np.asarray(summary(observed), dtype=float)
    weights = np.asarray(weights, dtype=float)
    names, prior = _check_inputs(models, observed_summary, weights, model_prior)
    if (schedule is None) == (n_generations is None):
        raise ValueError("give exactly one of schedule and n_generations")
    if schedule is not None:
        schedule = [float(e) for e in schedule]
        if not schedule or any(a <= b for a, b in zip(schedule, schedule[1:])) \
                or schedule[-1] <= 0:
            raise ValueError("schedule must be positive and strictly decreasing")
        n_gen = len(schedule)
    else:
        n_gen = int(n_generations)
        if n_gen < 1 or not 0 < quantile < 1:
            raise ValueError("n_generations >= 1 and 0 < quantile < 1")
    if n_particles < 2 or kernel_scale <= 0:
        raise ValueError("n_particles >= 2 and kernel_scale > 0")
    batch = int(batch_size or n_particles)
    budget = np.inf if max_simulations is None else int(max_simulations)
    M = len(models)
    gens: list[Generation] = []
    kernels = [None] * M
    stop = "n_generations"
    for t in range(n_gen):
        if schedule is not None:
            eps = schedule[t]
        elif t == 0:
            eps = np.inf
        else:
            prev = gens[-1]
            eps = _weighted_quantile(prev.distances, prev.weights, quantile)
            if not eps < prev.epsilon:
                stop = "tolerance stalled"
                break
        spent = sum(g.n_simulations for g in gens)
        gen = _generation(models, prior, kernels, eps, n_particles, batch, summary,
                          observed_summary, weights, rng, budget - spent)
        if gen is None:
            stop = "max_simulations"
            break
        gens.append(gen)
        if gen.acceptance_rate < min_acceptance:
            stop = "min_acceptance"
            break
        kernels = []
        for k, model in enumerate(models):
            sel = gen.model_index == k
            if isinstance(model, BankModel) or model.prior.dim == 0 or not sel.any():
                kernels.append(None)
            else:
                kernels.append(_Kernel(gen.theta[k], gen.weights[sel], model.prior, kernel_scale))
    if not gens:
        raise RuntimeError(f"no generation completed ({stop})")
    return ABCResult(model_names=names, model_prior=dict(zip(names, prior.tolist())),
                     observed_summary=observed_summary, summary_weights=weights,
                     summary=summary, generations=gens, stop_reason=stop)


def posterior_predictive(result: ABCResult, model: Model, *, n: int,
                         rng: np.random.Generator) -> np.ndarray:
    """(n, K) summaries: theta drawn from the model's final ABC particles by weight, simulated
    and summarised with the result's summary function.

    A bank model returns n bank rows drawn at random (its prior predictive: nothing is fitted).
    A simulator model with parameters but no particles left raises ValueError.
    """
    if isinstance(model, BankModel):
        return model.summaries[rng.integers(len(model.summaries), size=n)]
    theta, w = result.posterior(model.name)
    if model.prior.dim == 0:
        draws = np.empty((n, 0))
    elif len(theta) == 0:
        raise ValueError(f"{model.name} has no particles in the final generation")
    else:
        draws = theta[rng.choice(len(theta), size=n, p=w)]
    return np.asarray(result.summary(model.simulate(draws, rng)), dtype=float).reshape(n, -1)
