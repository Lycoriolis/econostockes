"""Stage 4 whole-model comparison: ABC-SMC with model choice in NumPy/SciPy (design §6 Stage 4,
ruling R7). sbi/torch are not used.

Models. A model is either
- `SimulatorModel(name, prior, simulate)`: a few parameters with an independent prior
  (`Prior`, scipy frozen univariate distributions) and `simulate(theta (n, p), rng)` returning
  n data sets (for instance (n, T, 8) inflows); or
- `BankModel(name, summaries)`: a fixed bank of summary vectors (n_bank, K) with nothing fitted:
  the agent model M4's prior-predictive runs, or (ruling R33) the VARX M3 as a fitted VARX plus
  residual-bootstrap draws, summarised by the caller with the same summary function.
The summary function and its weights are arguments (Stage 0 freezes them): every simulated data
set goes through `summary`, the observed data too; bank rows must already be summaries made by
the same function. The discrepancy is the weighted Euclidean distance
d = sqrt(sum_k w_k (s_k - s_obs,k)^2) (`weighted_distance`); a non-finite summary (failed
rollout) has d = inf and is rejected. `scale_weights` gives 1/MAD^2 weights from a pilot
(the sd where the MAD is 0).

Algorithm (Toni et al. 2009; Beaumont et al. 2009; adaptive tolerance as in Del Moral et al.
2012). Generation 0 is rejection ABC from the prior at tolerance eps_0 (inf for the adaptive
schedule). eps_t is either the given `schedule` or the weighted `quantile` of the previous
generation's distances. In each generation:
- Simulator models. Proposals go in batches, split over the simulator models in proportion to
  pi(m), until at least `n_particles` simulator particles are accepted; every accepted
  particle is kept (no cut at the end, which would drop the last-listed model first). For
  model m, if it had particles in generation t-1, theta is drawn from them by weight and moved
  by a Gaussian kernel with covariance `kernel_scale` x their weighted covariance (Beaumont:
  2); with no particles theta comes from the prior. A proposal outside the prior support is a
  rejected proposal: counted, not simulated, weight 0 (redrawing it instead would make the
  proposal density g_m / Z_m and inflate m's evidence near a prior bound). A simulated
  particle is accepted when d <= eps_t, with weight pi(theta | m) / g_m(theta), g_m the
  untruncated kernel mixture over m's previous particles (1 for a prior draw).
- Bank models are not sampled: every bank row's distance is computed, and the rows within
  eps_t are the bank's particles. `bank_hits` records how many distinct rows that is; a
  generation in which a bank has fewer than `min_bank_hits` rows is refused (the run stops and
  keeps the previous generation, stop_reason "min_bank_hits").

Evidence and model probabilities. For a simulator model, Z_m(eps_t) is estimated by
(sum of the weights of m's accepted particles) / (number of m's proposals, out-of-support ones
included): an unbiased importance-sampling estimate of Pr(d <= eps_t | m). For a bank,
Z_m = (rows within eps_t) / n_bank exactly. P_t(m) = pi(m) Z_m / sum_m' pi(m') Z_m'. Particle
weights are normalised so that model m's particles carry P_t(m) in total. Bayes factors divide
out the model prior. The run stops after `n_generations`, when eps stops decreasing, when the
simulator acceptance rate falls below `min_acceptance`, when a bank falls below
`min_bank_hits`, or when the next generation would exceed `max_simulations` (that generation
is dropped). The settings are recorded in `ABCResult.settings`.
Caveat (Robert et al. 2011): ABC model probabilities converge to the true ones only if the
summaries are sufficient for the model choice; with insufficient summaries they rank how well
each model reproduces the summaries. A bank's evidence is only as good as its rows: with
200-500 rows and a small eps it rests on a handful of them, hence `min_bank_hits`.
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
    """One population. Weights are normalised over all particles; model m's sum to P(m).

    evidence: per model, the estimate of Pr(d <= eps | m); n_proposals: per simulator model,
    proposals made (out-of-support ones included); n_outside: proposals outside the prior
    support; bank_hits: per bank model, distinct rows within eps. acceptance_rate is over the
    simulator proposals (over the bank rows when there is no simulator model).
    """

    epsilon: float
    model_index: np.ndarray          # (n,) index into the model list
    theta: list                      # per model, (n_m, p_m) parameters of its particles
    weights: np.ndarray              # (n,) normalised importance weights
    distances: np.ndarray            # (n,)
    model_probabilities: dict
    evidence: dict
    n_proposals: dict
    bank_hits: dict
    n_simulations: int
    n_outside: int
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
    settings: dict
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
        """(theta (n_m, p), weights summing to 1) of model `name` in the final generation.

        For a bank model theta is (hits, 0): the bank rows within the final eps.
        """
        k = self.model_names.index(name)
        g = self.final
        w = g.weights[g.model_index == k]
        return g.theta[k], (w / w.sum() if w.sum() > 0 else w)

    def bayes_factor(self, a: str, b: str) -> float:
        """Posterior odds of a over b divided by their prior odds.

        inf when P(b) = 0 < P(a); nan when both are 0.
        """
        p = self.model_probabilities
        prior_odds = self.model_prior[a] / self.model_prior[b]
        if p[b] == 0:
            return float("nan") if p[a] == 0 else float("inf")
        return (p[a] / p[b]) / prior_odds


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
    """n parameter proposals and the mask of those inside the prior support."""
    if model.prior.dim == 0:
        return np.empty((n, 0)), np.ones(n, dtype=bool)
    if kernel is None:
        return model.prior.sample(n, rng), np.ones(n, dtype=bool)
    theta = kernel.propose(n, rng)
    return theta, np.isfinite(model.prior.logpdf(theta))


def _log_weight(model, kernel, theta):
    """log pi(theta | m) - log g_m(theta); 0 for prior draws and parameter-free models."""
    if kernel is None or model.prior.dim == 0:
        return np.zeros(len(theta))
    return model.prior.logpdf(theta) - kernel.log_density(theta)


def _dim(model) -> int:
    return 0 if isinstance(model, BankModel) else model.prior.dim


def _generation(models, prior, kernels, epsilon, n_particles, batch_size, summary,
                observed, weights, rng, budget, min_bank_hits):
    """One population at epsilon; None (and the reason) if a budget or bank guard refuses it."""
    M = len(models)
    sims = [k for k, m in enumerate(models) if isinstance(m, SimulatorModel)]
    acc_th = [[] for _ in range(M)]
    acc_lw = [[] for _ in range(M)]
    acc_d = [[] for _ in range(M)]
    n_prop = dict.fromkeys(sims, 0)
    n_sim = n_out = n_nonfinite = n_acc = 0
    share = prior[sims] / prior[sims].sum() if sims else None
    while sims and n_acc < n_particles:
        if n_sim + n_out + batch_size > budget:
            return None, "max_simulations"
        counts = rng.multinomial(batch_size, share)
        for k, c in zip(sims, counts):
            if c == 0:
                continue
            model = models[k]
            theta, inside = _propose(model, kernels[k], c, rng)
            n_prop[k] += c
            n_out += int((~inside).sum())
            theta = theta[inside]
            if len(theta) == 0:
                continue
            n_sim += len(theta)
            s = np.asarray(summary(model.simulate(theta, rng)), dtype=float).reshape(len(theta), -1)
            d = weighted_distance(s, observed, weights)
            n_nonfinite += int((~np.isfinite(s).all(axis=1)).sum())
            ok = d <= epsilon
            acc_th[k].append(theta[ok])
            acc_lw[k].append(_log_weight(model, kernels[k], theta[ok]))
            acc_d[k].append(d[ok])
            n_acc += int(ok.sum())
    evidence, hits, logw_by_model = {}, {}, {}
    for k, model in enumerate(models):
        if isinstance(model, BankModel):
            d = weighted_distance(model.summaries, observed, weights)
            ok = d <= epsilon
            hits[model.name] = int(ok.sum())
            evidence[model.name] = hits[model.name] / len(model.summaries)
            acc_th[k] = [np.empty((hits[model.name], 0))]
            acc_d[k] = [d[ok]]
            logw_by_model[k] = np.zeros(hits[model.name])
        else:
            lw = np.concatenate(acc_lw[k]) if acc_lw[k] else np.empty(0)
            logw_by_model[k] = lw
            evidence[model.name] = (float(np.exp(special.logsumexp(lw) - np.log(n_prop[k])))
                                    if len(lw) else 0.0)
    if min_bank_hits and any(h < min_bank_hits for h in hits.values()):
        return None, "min_bank_hits"
    pz = np.array([prior[k] * evidence[m.name] for k, m in enumerate(models)])
    if pz.sum() <= 0:
        return None, "no particle accepted"
    probs = pz / pz.sum()
    m_idx, w, dist, theta = [], [], [], []
    for k in range(M):
        lw = logw_by_model[k]
        theta.append(np.vstack(acc_th[k]) if acc_th[k] else np.empty((0, _dim(models[k]))))
        dist.append(np.concatenate(acc_d[k]) if acc_d[k] else np.empty(0))
        m_idx.append(np.full(len(lw), k))
        wk = np.exp(lw - lw.max()) if len(lw) else lw
        w.append(probs[k] * wk / wk.sum() if len(lw) else wk)
    w = np.concatenate(w)
    if sims:
        acceptance = n_acc / (n_sim + n_out)
    else:
        acceptance = sum(hits.values()) / sum(len(models[k].summaries) for k in range(M))
    names = [m.name for m in models]
    return Generation(
        epsilon=float(epsilon), model_index=np.concatenate(m_idx), theta=theta, weights=w,
        distances=np.concatenate(dist), model_probabilities=dict(zip(names, probs.tolist())),
        evidence=evidence, n_proposals={names[k]: v for k, v in n_prop.items()}, bank_hits=hits,
        n_simulations=n_sim, n_outside=n_out, n_nonfinite=n_nonfinite,
        acceptance_rate=float(acceptance), ess=float(1 / (w**2).sum())), ""


def abc_smc(models: Sequence[Model], observed, *, summary: Callable[[np.ndarray], np.ndarray],
            weights, n_particles: int, rng: np.random.Generator, n_generations: int | None = None,
            schedule: Sequence[float] | None = None, quantile: float = 0.5,
            model_prior: Sequence[float] | None = None, kernel_scale: float = 2.0,
            min_acceptance: float = 0.0, min_bank_hits: int = 0, batch_size: int | None = None,
            max_simulations: int | None = None) -> ABCResult:
    """ABC-SMC over models and their parameters; see the module docstring.

    observed: the observed data (passed through `summary`). Give either `schedule` (eps_0 >
    eps_1 > ..., frozen in Stage 0) or `n_generations` (adaptive, eps_0 = inf, then the weighted
    `quantile` of the previous distances). `max_simulations` counts proposals (simulated or
    outside the prior support).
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
    if n_particles < 2 or kernel_scale <= 0 or min_bank_hits < 0:
        raise ValueError("n_particles >= 2, kernel_scale > 0 and min_bank_hits >= 0")
    batch = int(batch_size or n_particles)
    budget = np.inf if max_simulations is None else int(max_simulations)
    settings = dict(n_particles=n_particles, n_generations=n_generations,
                    schedule=None if schedule is None else list(schedule), quantile=quantile,
                    kernel_scale=kernel_scale, min_acceptance=min_acceptance,
                    min_bank_hits=min_bank_hits, batch_size=batch,
                    max_simulations=max_simulations, model_prior=prior.tolist())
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
        spent = sum(g.n_simulations + g.n_outside for g in gens)
        gen, reason = _generation(models, prior, kernels, eps, n_particles, batch, summary,
                                  observed_summary, weights, rng, budget - spent, min_bank_hits)
        if gen is None:
            stop = reason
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
                     summary=summary, settings=settings, generations=gens, stop_reason=stop)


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
