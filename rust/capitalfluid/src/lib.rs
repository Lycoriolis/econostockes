//! Capital as a compressible fluid in a closed square box (docs/capital-fluid-model.md).
//!
//! Finite volumes, MUSCL + HLLC, SSP-RK2. The pressure and the pull of the depressions are balanced
//! exactly at rest (hydrostatic reconstruction), for both isothermal Boltzmann equilibrium and
//! non-isothermal stationary pressure balance, so a settled economy stays settled. Capital only
//! moves through cell faces, so the total is conserved to rounding.

pub mod life;
pub mod react;

/// Ghost layers on each side.
const G: usize = 2;

#[derive(Clone, Copy, Debug)]
pub struct Company {
    pub x: f64,
    pub y: f64,
    /// How well it is doing: the depth of its dip in the potential.
    pub depth: f64,
    /// How agitated it is: extra temperature at its centre.
    pub heat: f64,
    pub size: f64,
}

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub n: usize,
    pub len: f64,
    pub gamma0: f64,
    pub nu0: f64,
    pub kappa: f64,
    pub tau: f64,
    /// The lubricant: friction and viscosity are divided by `1 + credit`.
    pub credit: f64,
}

impl Default for Params {
    fn default() -> Self {
        Params { n: 96, len: 10.0, gamma0: 2.0, nu0: 0.3, kappa: 0.1, tau: 1.0, credit: 0.0 }
    }
}

impl Params {
    /// The same fluid with its momentum multiplied by `m`, on a clock that runs `1/sqrt(m)` times
    /// faster. Newton's law `m a = F` keeps its form when times, frictions and viscosity grow by
    /// that factor and heat spreads that much slower, so the solver needs no change.
    pub fn with_inertia(self, m: f64) -> (Self, f64) {
        let c = 1.0 / m.sqrt();
        let p = Params {
            gamma0: self.gamma0 * c,
            nu0: self.nu0 * c,
            kappa: self.kappa / c,
            tau: self.tau * c,
            ..self
        };
        (p, c)
    }
}

pub struct Fluid {
    pub p: Params,
    pub t: f64,
    w: usize,
    dx: f64,
    pub rho: Vec<f64>,
    pub mx: Vec<f64>,
    pub my: Vec<f64>,
    pub temp: Vec<f64>,
    pub phi: Vec<f64>,
    target: Vec<f64>,
    /// Credit at each place. When present it replaces the single number `p.credit`.
    pub oil: Option<Vec<f64>>,
    /// No company has been hot so far, so the temperature is 1 everywhere.
    cold: bool,
    /// exp(phi), used while cold instead of calling exp at every face.
    pull: Vec<f64>,
    u: Vec<f64>,
    v: Vec<f64>,
    pres: Vec<f64>,
    d: [Vec<f64>; 4],
}

/// Monotonised-central slope.
#[inline]
fn slope(a: f64, b: f64) -> f64 {
    let s = 0.5 * (1.0f64.copysign(a) + 1.0f64.copysign(b));
    s * (0.5 * (a + b).abs()).min(2.0 * a.abs()).min(2.0 * b.abs())
}

impl Fluid {
    pub fn new(p: Params) -> Self {
        let w = p.n + 2 * G;
        let z = || vec![0.0; w * w];
        Fluid {
            p,
            t: 0.0,
            w,
            dx: p.len / p.n as f64,
            rho: vec![1.0; w * w],
            mx: z(),
            my: z(),
            temp: vec![1.0; w * w],
            phi: z(),
            target: vec![1.0; w * w],
            oil: None,
            cold: true,
            pull: vec![1.0; w * w],
            u: z(),
            v: z(),
            pres: vec![1.0; w * w],
            d: [z(), z(), z(), z()],
        }
    }

    #[inline]
    pub fn at(&self, i: usize, j: usize) -> usize {
        (j + G) * self.w + i + G
    }

    /// Cell centre.
    #[inline]
    pub fn pos(&self, i: usize) -> f64 {
        (i as f64 + 0.5) * self.dx
    }

    pub fn dx(&self) -> f64 {
        self.dx
    }

    pub fn set_companies(&mut self, cs: &[Company]) {
        let n = self.p.n;
        self.phi.fill(0.0);
        self.target.fill(1.0);
        self.cold &= cs.iter().all(|c| c.heat == 0.0);
        for c in cs {
            let reach = 5.0 * c.size;
            let lo = |x: f64| (((x - reach) / self.dx).floor().max(0.0)) as usize;
            let hi = |x: f64| (((x + reach) / self.dx).ceil().max(0.0) as usize).min(n);
            for j in lo(c.y)..hi(c.y) {
                for i in lo(c.x)..hi(c.x) {
                    let (dx, dy) = (self.pos(i) - c.x, self.pos(j) - c.y);
                    let g = (-(dx * dx + dy * dy) / (2.0 * c.size * c.size)).exp();
                    let k = self.at(i, j);
                    self.phi[k] -= c.depth * g;
                    self.target[k] += c.heat * g;
                }
            }
        }
        mirror(&mut self.phi, n, self.w, 1.0, 1.0);
        for (e, f) in self.pull.iter_mut().zip(&self.phi) {
            *e = f.exp();
        }
    }

    pub fn total(&self) -> f64 {
        self.sum(|s, k| s.rho[k])
    }

    /// Sum over cells times the cell area.
    pub fn sum(&self, f: impl Fn(&Self, usize) -> f64) -> f64 {
        let mut s = 0.0;
        for j in 0..self.p.n {
            for i in 0..self.p.n {
                s += f(self, self.at(i, j));
            }
        }
        s * self.dx * self.dx
    }

    /// Capital within `radius` of a point.
    pub fn capital_near(&self, x: f64, y: f64, radius: f64) -> f64 {
        disc(self, &self.rho, x, y, radius)
    }

    /// The resting state for the present depressions, at temperature 1: rho = C exp(-phi).
    pub fn resting(&self) -> Vec<f64> {
        let z = self.sum(|s, k| (-s.phi[k]).exp());
        let c = self.total() / z;
        self.phi.iter().map(|f| c * (-f).exp()).collect()
    }

    /// Share of all capital that would have to move to reach the resting state.
    pub fn misplaced(&self) -> f64 {
        let eq = self.resting();
        0.5 * self.sum(|s, k| (s.rho[k] - eq[k]).abs()) / self.total()
    }

    /// Capital-weighted root mean square speed.
    pub fn agitation(&self) -> f64 {
        let e = self.sum(|s, k| (s.mx[k].powi(2) + s.my[k].powi(2)) / s.rho[k]);
        (e / self.total()).sqrt()
    }

    fn lubricated(&self, x: f64) -> f64 {
        x / (1.0 + self.p.credit)
    }

    fn primitives(&mut self) -> f64 {
        let (n, w) = (self.p.n, self.w);
        let mut fastest: f64 = 0.0;
        for k in 0..w * w {
            self.u[k] = self.mx[k] / self.rho[k];
            self.v[k] = self.my[k] / self.rho[k];
        }
        for j in 0..n {
            for i in 0..n {
                let k = self.at(i, j);
                let c = self.temp[k].sqrt();
                fastest = fastest.max(self.u[k].abs() + self.v[k].abs() + 2.0 * c);
            }
        }
        mirror(&mut self.rho, n, w, 1.0, 1.0);
        mirror(&mut self.temp, n, w, 1.0, 1.0);
        mirror(&mut self.u, n, w, -1.0, 1.0);
        mirror(&mut self.v, n, w, 1.0, -1.0);
        for k in 0..w * w {
            self.pres[k] = self.rho[k] * self.temp[k];
        }
        fastest
    }

    fn rates(&mut self) {
        let nu = self.lubricated(self.p.nu0);
        let (n, w, h) = (self.p.n, self.w, 1.0 / self.dx);
        let mut d = std::mem::take(&mut self.d);
        for a in d.iter_mut() {
            a.fill(0.0);
        }
        for dir in 0..2 {
            let (s, o) = if dir == 0 { (1, w) } else { (w, 1) };
            let (un, ut) = if dir == 0 { (&self.u, &self.v) } else { (&self.v, &self.u) };
            let (r, t, p, phi) = (&self.rho, &self.temp, &self.pres, &self.phi);
            let (cold, pull, oil) = (self.cold, &self.pull, self.oil.as_deref());
            for b in 0..n {
                for a in 0..=n {
                    // The face between cell `l` and cell `q = l + s`.
                    let q = if dir == 0 { (b + G) * w + a + G } else { (a + G) * w + b + G };
                    let l = q - s;
                    let face = 0.5 * (phi[l] + phi[q]);
                    // Face hydrostatic factor using midpoint temperature so el * eq == 1 and
                    // grad(p) = -(p/T) grad(phi) stays second-order well-balanced when T varies.
                    let (el, eq) = if cold {
                        let e = (pull[l] / pull[q]).sqrt();
                        (e, 1.0 / e)
                    } else {
                        let tf = 0.5 * (t[l] + t[q]);
                        let e = ((phi[l] - face) / tf).exp();
                        (e, 1.0 / e)
                    };
                    // Reconstruct pressure relative to local hydrostatic balance, then derive rho = p / T.
                    let rest_p = |k: usize, m: usize| {
                        p[m] * if cold {
                            pull[m] / pull[k]
                        } else {
                            ((phi[m] - phi[k]) / (0.5 * (t[k] + t[m]))).exp()
                        }
                    };
                    let sl = slope(p[l] - rest_p(l, l - s), rest_p(l, q) - p[l]);
                    let sq = slope(p[q] - rest_p(q, l), rest_p(q, q + s) - p[q]);
                    let pl_f = ((p[l] + 0.5 * sl) * el).max(1e-12);
                    let pr_f = ((p[q] - 0.5 * sq) * eq).max(1e-12);
                    let rec = |f: &[f64]| {
                        (
                            f[l] + 0.5 * slope(f[l] - f[l - s], f[q] - f[l]),
                            f[q] - 0.5 * slope(f[q] - f[l], f[q + s] - f[q]),
                        )
                    };
                    let ((ul, ur), (vl, vr)) = (rec(un), rec(ut));
                    let (tl, tr) = if cold {
                        (1.0, 1.0)
                    } else {
                        let (a, b) = rec(t);
                        (a.max(1e-6), b.max(1e-6))
                    };
                    let (rl, rr) = (pl_f / tl, pr_f / tr);
                    let (cl, cr) = if cold { (1.0, 1.0) } else { (tl.sqrt(), tr.sqrt()) };
                    let sl_w = (ul - cl).min(ur - cr);
                    let sr_w = (ul + cl).max(ur + cr);
                    let wall = a == 0 || a == n;
                    // HLLC flux: preserves stationary contacts (u = 0, p = const, varying T/rho).
                    let (mut fm, mut fn_, mut ft) = if sl_w >= 0.0 {
                        (rl * ul, rl * ul * ul + pl_f, rl * ul * vl)
                    } else if sr_w <= 0.0 {
                        (rr * ur, rr * ur * ur + pr_f, rr * ur * vr)
                    } else {
                        let dl = rl * (sl_w - ul);
                        let dr = rr * (sr_w - ur);
                        let s_star = (pr_f - pl_f + dl * ul - dr * ur) / (dl - dr);
                        if s_star > sl_w && s_star < sr_w {
                            let p_star = 0.5
                                * (pl_f + dl * (s_star - ul) + pr_f + dr * (s_star - ur));
                            if s_star >= 0.0 {
                                let r_star = dl / (sl_w - s_star);
                                (
                                    r_star * s_star,
                                    r_star * s_star * s_star + p_star,
                                    r_star * s_star * vl,
                                )
                            } else {
                                let r_star = dr / (sr_w - s_star);
                                (
                                    r_star * s_star,
                                    r_star * s_star * s_star + p_star,
                                    r_star * s_star * vr,
                                )
                            }
                        } else {
                            let lo = sl_w.min(0.0);
                            let hi = sr_w.max(0.0);
                            let hll = |fl: f64, fr: f64, ql: f64, qr: f64| {
                                (hi * fl - lo * fr + lo * hi * (qr - ql)) / (hi - lo)
                            };
                            let m_f = hll(rl * ul, rr * ur, rl, rr);
                            let n_f =
                                hll(rl * ul * ul + pl_f, rr * ur * ur + pr_f, rl * ul, rr * ur);
                            (m_f, n_f, m_f * if m_f > 0.0 { vl } else { vr })
                        }
                    };
                    if wall {
                        fm = 0.0;
                        ft = 0.0;
                    }
                    // Viscous stress at the face.
                    let nu = match oil {
                        Some(c) => self.p.nu0 / (1.0 + 0.5 * (c[l] + c[q])),
                        None => nu,
                    };
                    // Between a full cell and a nearly empty one the average would throw the light
                    // cell about faster than the step allows, so the lighter one sets a limit.
                    let mu = nu * (0.5 * (r[l] + r[q])).min(2.0 * r[l].min(r[q]));
                    let dn = |f: &[f64]| (f[q] - f[l]) * h;
                    let dt_ = |f: &[f64]| (f[l + o] + f[q + o] - f[l - o] - f[q - o]) * 0.25 * h;
                    fn_ -= mu * (4.0 / 3.0 * dn(un) - 2.0 / 3.0 * dt_(ut));
                    ft -= mu * (dn(ut) + dt_(un));
                    let (kn, kt) = if dir == 0 { (1, 2) } else { (2, 1) };
                    // The pull, written as the pressure the resting profile would have at the face.
                    let (pl, pq) = (p[l] * el, p[q] * eq);
                    if a > 0 {
                        d[0][l] -= fm * h;
                        d[kn][l] += (pl - fn_) * h;
                        d[kt][l] -= ft * h;
                    }
                    if a < n {
                        d[0][q] += fm * h;
                        d[kn][q] += (fn_ - pq) * h;
                        d[kt][q] += ft * h;
                    }
                }
            }
        }
        let (kap, tau) = (self.p.kappa * h * h, 1.0 / self.p.tau);
        for j in 0..if self.cold { 0 } else { n } {
            for i in 0..n {
                let k = self.at(i, j);
                let t = &self.temp;
                let up = |vel: f64, s: usize| {
                    vel * h * if vel > 0.0 { t[k] - t[k - s] } else { t[k + s] - t[k] }
                };
                d[3][k] = kap * (t[k - 1] + t[k + 1] + t[k - w] + t[k + w] - 4.0 * t[k])
                    - up(self.u[k], 1)
                    - up(self.v[k], w)
                    + (self.target[k] - t[k]) * tau;
            }
        }
        self.d = d;
    }

    /// The longest stable step from the present state.
    pub fn longest(&mut self) -> f64 {
        let fastest = self.primitives();
        let heat = if self.cold { 0.0 } else { self.p.kappa };
        let nu = match &self.oil {
            Some(c) => self.p.nu0 / (1.0 + c.iter().copied().fold(f64::INFINITY, f64::min)),
            None => self.lubricated(self.p.nu0),
        };
        (0.45 * self.dx / fastest).min(0.15 * self.dx * self.dx / nu.max(heat).max(1e-9))
    }

    /// Advance by an exact step `dt` (caller must ensure `dt <= self.longest()`).
    pub(crate) fn step_with_dt(&mut self, dt: f64) {
        assert!(dt > 1e-13, "the fluid's clock has stopped at {}", self.t);
        let old = [self.rho.clone(), self.mx.clone(), self.my.clone(), self.temp.clone()];
        for stage in 0..2 {
            self.primitives();
            self.rates();
            for (f, field) in
                [&mut self.rho, &mut self.mx, &mut self.my, &mut self.temp].into_iter().enumerate()
            {
                for j in 0..self.p.n {
                    let row = (j + G) * self.w + G;
                    for k in row..row + self.p.n {
                        let next = field[k] + dt * self.d[f][k];
                        field[k] = if stage == 0 { next } else { 0.5 * (old[f][k] + next) };
                    }
                }
            }
        }
        if let Some(c) = &self.oil {
            for j in 0..self.p.n {
                let row = (j + G) * self.w + G;
                for k in row..row + self.p.n {
                    let keep = (-self.p.gamma0 * dt / (1.0 + c[k])).exp();
                    self.mx[k] *= keep;
                    self.my[k] *= keep;
                }
            }
        } else {
            let keep = (-self.lubricated(self.p.gamma0) * dt).exp();
            self.mx.iter_mut().for_each(|m| *m *= keep);
            self.my.iter_mut().for_each(|m| *m *= keep);
        }
        mirror(&mut self.rho, self.p.n, self.w, 1.0, 1.0);
        mirror(&mut self.temp, self.p.n, self.w, 1.0, 1.0);
        self.t += dt;
    }

    /// One step no longer than `limit`. Returns its length.
    pub fn step(&mut self, limit: f64) -> f64 {
        let dt = self.longest().min(limit);
        self.step_with_dt(dt);
        dt
    }

    pub fn run_to(&mut self, t: f64) {
        while self.t < t - 1e-12 {
            self.step(t - self.t);
        }
    }

    /// Cell averages on a coarse `m` x `m` map.
    pub fn coarse(&self, f: &[f64], m: usize) -> Vec<f64> {
        let b = self.p.n / m;
        let mut out = Vec::with_capacity(m * m);
        for cj in 0..m {
            for ci in 0..m {
                let mut s = 0.0;
                for j in 0..b {
                    for i in 0..b {
                        s += f[self.at(ci * b + i, cj * b + j)];
                    }
                }
                out.push(s / (b * b) as f64);
            }
        }
        out
    }
}

pub fn disc(s: &Fluid, f: &[f64], x: f64, y: f64, radius: f64) -> f64 {
    let mut c = 0.0;
    for j in 0..s.p.n {
        for i in 0..s.p.n {
            if (s.pos(i) - x).powi(2) + (s.pos(j) - y).powi(2) <= radius * radius {
                c += f[s.at(i, j)];
            }
        }
    }
    c * s.dx * s.dx
}

/// Closed walls: copy the edge cells outward, flipping the velocity across the wall.
fn mirror(f: &mut [f64], n: usize, w: usize, sx: f64, sy: f64) {
    for j in G..n + G {
        for g in 0..G {
            f[j * w + G - 1 - g] = sx * f[j * w + G + g];
            f[j * w + G + n + g] = sx * f[j * w + G + n - 1 - g];
        }
    }
    for g in 0..G {
        for i in 0..w {
            f[(G - 1 - g) * w + i] = sy * f[(G + g) * w + i];
            f[(G + n + g) * w + i] = sy * f[(G + n - 1 - g) * w + i];
        }
    }
}

/// Small seeded generator (SplitMix64), so every run can be repeated.
pub struct Rng(pub u64);

impl Rng {
    pub fn uniform(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }

    pub fn normal(&mut self) -> f64 {
        let r = (-2.0 * (1.0 - self.uniform()).ln()).sqrt();
        r * (std::f64::consts::TAU * self.uniform()).cos()
    }
}
