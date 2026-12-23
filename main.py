
import numpy as np
import matplotlib.pyplot as plt
from scipy.special import gamma as gamma_fn

C, H = 2.998e10, 6.626e-27
E_CH, M_E, SIGMA_T = 4.803e-10, 9.109e-28, 6.652e-25
MEC2 = M_E * C**2

# Mrk 421-like parameters (illustrative)
BASE = dict(delta=25.0, B=0.1, R=1e16, u_e=0.01, g_min=1e2, g_break=5e4,
            g_max=1e6, p1=2.2, p2=3.8)
Z, D_L = 0.031, 4.2e26


def electrons(p):
    """Broken power law N(gamma) for the whole blob."""
    g = np.logspace(np.log10(p["g_min"]), np.log10(p["g_max"]), 200)
    n = np.where(g < p["g_break"], (g / p["g_break"])**-p["p1"],
                 (g / p["g_break"])**-p["p2"])
    n *= p["u_e"] / np.trapezoid(n * g * MEC2, g)          # per cm^3
    return g, n * 4 / 3 * np.pi * p["R"]**3


def synchrotron(nu, g, n, B):
    """Luminosity per Hz in the blob frame."""
    nu_c = 3 * g**2 * E_CH * B / (4 * np.pi * M_E * C)
    power = 4 / 3 * SIGMA_T * C * g**2 * B**2 / (8 * np.pi)
    x = nu[:, None] / nu_c
    kernel = x**(1 / 3) * np.exp(-x) / gamma_fn(4 / 3)
    return np.trapezoid(n * power / nu_c * kernel, g, axis=1)


def inverse_compton(nu1, nu_seed, l_seed, g, n, R):
    n_eps = 3 * l_seed / (4 * np.pi * R**2 * C * H**2 * nu_seed)  # photons/cm^3/erg
    eps = H * nu_seed
    out = []
    for e1 in H * nu1:
        ratio = (e1 / (g * MEC2))[:, None]
        big_g = (4 * g / MEC2)[:, None] * eps[None, :]
        with np.errstate(divide="ignore", invalid="ignore"):
            q = ratio / (big_g * (1 - ratio))
            ok = (ratio < 1) & (q <= 1) & (q >= 1 / (4 * g[:, None]**2))
            q = np.where(ok, q, 1.0)
            f = (2 * q * np.log(q) + (1 + 2 * q) * (1 - q)
                 + (big_g * q)**2 * (1 - q) / (2 * (1 + big_g * q)))
        rate = np.where(ok, f, 0) * n_eps / eps
        inner = np.trapezoid(rate, eps, axis=1) * 3 * SIGMA_T * C / (4 * g**2)
        out.append(H * e1 * np.trapezoid(n * inner, g))
    return np.array(out)


def sed(p):
    g, n = electrons(p)
    nu_s = np.logspace(9, 21, 160)
    l_s = synchrotron(nu_s, g, n, p["B"])
    nu_c = np.logspace(14, 27, 120)
    l_c = inverse_compton(nu_c, nu_s, l_s, g, n, p["R"])

    def observe(nu, lum):
        return (nu * p["delta"] / (1 + Z),
                p["delta"]**4 * nu * lum / (4 * np.pi * D_L**2))

    return observe(nu_s, l_s), observe(nu_c, l_c)


def main():
    plt.figure(figsize=(10, 6))
    print(f"{'B (G)':>6s}{'sync peak (Hz)':>16s}{'SSC peak (Hz)':>15s}{'SSC/sync':>10s}")
    for i, b in enumerate((0.05, 0.1, 0.2)):
        (nu_s, f_s), (nu_c, f_c) = sed(dict(BASE, B=b))
        print(f"{b:6.2f}{nu_s[f_s.argmax()]:16.2e}{nu_c[f_c.argmax()]:15.2e}"
              f"{f_c.max() / f_s.max():10.2f}")
        plt.loglog(nu_s, f_s, color=f"C{i}", label=f"B = {b} G")
        plt.loglog(nu_c, f_c, "--", color=f"C{i}")
    plt.ylim(1e-14, 1e-8)
    plt.xlabel("Observed frequency (Hz)")
    plt.ylabel(r"$\nu F_\nu$ (erg cm$^{-2}$ s$^{-1}$)")
    plt.title("Synchrotron (solid) and self-Compton (dashed)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("blazar_sed.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    main()
