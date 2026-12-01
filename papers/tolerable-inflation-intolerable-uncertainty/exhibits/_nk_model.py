"""Shared model of the tolerance exhibits (the leading underscore keeps it out of the runner).

Textbook NK DSGE (Gali 2015, ch. 3-5) with a tolerance rule; optimal tolerance when the supply share s
and the Phillips slope kappa are not observed (published ranges), all other coefficients at Gali's baseline.

Model (log-linear, quarterly, pi and y are deviations; paper notation d = pi - target):
  NKPC : pi_t = beta E pi_{t+1} + kappa y_t + u_t                      (u: cost-push, AR(1) rho_u)
  DIS  : y_t  = E y_{t+1} - sigma (i_t - E pi_{t+1}) + v_t             (v: demand, AR(1) rho_v; sigma = IES)
  Rule : i_t  = phi_pi (pi_t - m_t) + phi_y y_t,  m_t = lam * Pi_t     (paper eqs. taylor/target)
  Impulse observed by the bank, composition not:  Pi_t = u_t + kappa' v_t,  kappa' = kappa/(1+sigma phi_y)
  Share: s = Var(u)/Var(Pi) (variance share, Var(Pi) normalised to 1)
  Welfare loss (Gali): L = Var(pi) + (kappa/eps) Var(y)   [unconditional, per quarter]
The bank chooses lam without knowing (s, kappa): Bayesian (uniform priors) and minimax-regret choices.
Solution: Blanchard-Kahn on A E x' = B x, x = (u, v, pi, y); checked against the closed-form MSV solution
and by stochastic simulation."""

import numpy as np

# ---- Gali (2015, 2nd ed.) baseline -------------------------------------------------------------
beta, sigma, eps, phi_pi, phi_y = 0.99, 1.0, 9.0, 1.5, 0.5 / 4
GALI = dict(alpha=0.25, phi=5.0, theta=0.75)
lam_p = (
    (1 - GALI["theta"])
    * (1 - beta * GALI["theta"])
    / GALI["theta"]
    * (1 - GALI["alpha"])
    / (1 - GALI["alpha"] + GALI["alpha"] * eps)
)
kappa_gali = lam_p * (
    sigma**-1 + (GALI["phi"] + GALI["alpha"]) / (1 - GALI["alpha"])
)  # Gali's kappa (sigma=1 -> same)
rho_v_base, rho_u_base = (
    0.5,
    0.5,
)  # Gali's demand (preference) shock persistence; cost-push set equal
# ---- published ranges (paper, Section 5.1 sources) ----------------------------------------------
K_RANGE = (0.009, 0.029)  # euro-area slope, quarterly, output gap (paper's published range)
S_RANGE = (0.50, 0.75)  # supply share of the 2021-23 surge (Shapiro; Bernanke-Blanchard)


def solve_bk(kappa, lam, rho_u, rho_v, phi_y=phi_y):
    kp = kappa / (1 + sigma * phi_y)
    A = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, beta, 0], [0, 0, sigma, 1.0]])
    B = np.array(
        [
            [rho_u, 0, 0, 0],
            [0, rho_v, 0, 0],
            [-1, 0, 1, -kappa],
            [
                -sigma * phi_pi * lam,
                -1 - sigma * phi_pi * lam * kp,
                sigma * phi_pi,
                1 + sigma * phi_y,
            ],
        ]
    )
    M = np.linalg.solve(A, B)
    w, V = np.linalg.eig(M.T)  # left eigenvectors of M
    unst = np.abs(w) > 1
    if unst.sum() != 2:
        raise ValueError(f"BK fails: {unst.sum()} unstable roots")
    W = np.real_if_close(V[:, unst].T)  # rows: w' x_t = 0
    F = -np.linalg.solve(W[:, 2:], W[:, :2])  # jumps = F @ states
    return np.real(F), kp


def solve_msv(kappa, lam, rho, e_u, e_v, c):
    # a = beta rho a + kappa b + e_u ;  b = rho b - sigma(phi_pi(a - lam c) + phi_y b - rho a) + e_v
    Mx = np.array([[1 - beta * rho, -kappa], [sigma * (phi_pi - rho), 1 - rho + sigma * phi_y]])
    return np.linalg.solve(Mx, [e_u, e_v + sigma * phi_pi * lam * c])


def loss(kappa, s, lam, rho_u=rho_u_base, rho_v=rho_v_base, phi_y=phi_y):
    F, kp = solve_bk(kappa, lam, rho_u, rho_v, phi_y)
    Vu = s
    Vv = (1 - s) / kp**2  # Var(u)=s, Var(kp v)=1-s
    vpi = F[0, 0] ** 2 * Vu + F[0, 1] ** 2 * Vv
    vy = F[1, 0] ** 2 * Vu + F[1, 1] ** 2 * Vv
    return vpi + kappa / eps * vy


def loss_discretion_fullinfo(kappa, s, rho_u=rho_u_base):
    # Gali ch.5: optimal discretion offsets demand fully; pi = eps*kappa... : pi = u/(1+eps*kappa-beta rho_u)*(kappa^2/theta... )
    th = kappa / eps
    a = th / (kappa**2 + th * (1 - beta * rho_u))
    b = -kappa / (kappa**2 + th * (1 - beta * rho_u))
    return s * (a**2 + th * b**2)


def pass_through(kappa, s, lam, rho, phi):
    global phi_pi
    old = phi_pi
    phi_pi = phi
    F, kp = solve_bk(kappa, lam, rho, rho)
    phi_pi = old
    return s * F[0, 0] + (1 - s) * F[0, 1] / kp  # impact inflation per unit impulse


def L_at(kappa, s, lam, rho, phi):
    global phi_pi
    old = phi_pi
    phi_pi = phi
    out = loss(kappa, s, lam, rho_u=rho, rho_v=rho)
    phi_pi = old
    return out
