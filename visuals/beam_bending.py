
from pathlib import Path
from uuid import uuid4

import numpy as np

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


OUTPUT_DIR = (
    Path(__file__).resolve().parent.parent
    / "generated"
)


def compute_central_load_deflection(x, P, L, E, I):

    distance = np.minimum(x, L - x)

    return (
        P * distance
        * (3 * L**2 - 4 * distance**2)
        / (48 * E * I)
    )


def generate_beam_bending_diagram(
    load_kN=10.0,
    length_m=2.0,
    E_GPa=200.0,
    I_m4=8.33e-7,
    save_path=None
):

    values = [load_kN, length_m, E_GPa, I_m4]

    if not all(
        np.isfinite(v) and v > 0
        for v in values
    ):
        raise ValueError(
            "Beam parameters must be positive and finite."
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if save_path is None:

        save_path = (
            OUTPUT_DIR
            / f"beam_{uuid4().hex}.png"
        )

    save_path = Path(save_path)

    save_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Convert to SI units
    P = load_kN * 1000
    L = length_m
    E = E_GPa * 1e9
    I = I_m4

    delta = P * L**3 / (48 * E * I)
    moment = P * L / 4

    x = np.linspace(0, L, 501)

    y = compute_central_load_deflection(
        x, P, L, E, I
    )

    # Normalised, exaggerated deformation
    xn = x / L
    yn = -0.18 * y / delta

    bg = "#0d1521"
    cyan = "#22d3ee"
    text = "#e2e8f0"
    muted = "#94a3b8"
    red = "#f87171"
    blue = "#60a5fa"
    amber = "#fbbf24"

    fig = Figure(
        figsize=(10, 6),
        dpi=140,
        facecolor=bg
    )

    FigureCanvasAgg(fig)

    ax = fig.add_axes(
        [0.07, 0.25, 0.86, 0.59]
    )

    ax.set_facecolor(bg)

    fig.suptitle(
        "BENDING OF A SIMPLY SUPPORTED BEAM",
        color=cyan,
        fontsize=16,
        fontweight="bold",
        y=0.96
    )

    fig.text(
        0.5, 0.89,
        "Central point load | Linear-elastic model",
        color=muted,
        fontsize=10,
        ha="center"
    )

    # Original beam axis
    ax.plot(
        [0, 1], [0, 0],
        "--",
        color=muted,
        linewidth=1.2
    )

    thickness = 0.014

    # Deformed beam
    ax.fill_between(
        xn,
        yn - thickness,
        yn + thickness,
        color=cyan,
        alpha=0.13
    )

    # Compression and tension fibres
    ax.plot(
        xn, yn + thickness,
        color=red,
        linewidth=2.8
    )

    ax.plot(
        xn, yn - thickness,
        color=blue,
        linewidth=2.8
    )

    # Neutral axis
    ax.plot(
        xn, yn,
        "--",
        color=text,
        linewidth=1.1
    )

    # Supports
    for position in [0, 1]:

        ax.plot(
            position,
            -0.045,
            marker="^",
            markersize=17,
            markerfacecolor="#263344",
            markeredgecolor=muted
        )

        ax.plot(
            [position - 0.045,
             position + 0.045],
            [-0.076, -0.076],
            color=muted,
            linewidth=1.5
        )

    # Applied load
    ax.annotate(
        "",
        xy=(0.5, -0.18 + thickness),
        xytext=(0.5, 0.17),
        arrowprops={
            "arrowstyle": "-|>",
            "color": amber,
            "lw": 2.4
        }
    )

    ax.text(
        0.5, 0.19,
        f"P = {load_kN:g} kN",
        color=amber,
        fontsize=12,
        ha="center"
    )

    # Fibre labels
    ax.annotate(
        "Compression",
        xy=(0.23, yn[115] + thickness),
        xytext=(0.08, 0.095),
        color=red,
        fontsize=11,
        arrowprops={
            "arrowstyle": "-",
            "color": red
        }
    )

    ax.annotate(
        "Tension",
        xy=(0.73, yn[365] - thickness),
        xytext=(0.82, -0.24),
        color=blue,
        fontsize=11,
        arrowprops={
            "arrowstyle": "-",
            "color": blue
        }
    )

    ax.annotate(
        "Neutral axis",
        xy=(0.5, -0.18),
        xytext=(0.34, -0.27),
        color=text,
        fontsize=10,
        arrowprops={
            "arrowstyle": "-",
            "color": muted
        }
    )

    # Maximum deflection
    ax.annotate(
        "",
        xy=(0.61, -0.18),
        xytext=(0.61, 0),
        arrowprops={
            "arrowstyle": "<->",
            "color": cyan
        }
    )

    ax.text(
        0.63, -0.09,
        "Deflection",
        color=cyan,
        fontsize=10
    )

    # Beam span
    ax.annotate(
        "",
        xy=(0, -0.34),
        xytext=(1, -0.34),
        arrowprops={
            "arrowstyle": "<->",
            "color": muted
        }
    )

    ax.text(
        0.5, -0.38,
        f"Span L = {L:g} m",
        color=text,
        fontsize=11,
        ha="center"
    )

    ax.set_xlim(-0.12, 1.12)
    ax.set_ylim(-0.42, 0.24)
    ax.axis("off")

    # Calculation summary
    fig.text(
        0.08, 0.18,
        f"MAXIMUM DEFLECTION: {delta * 1000:.3f} mm",
        color=cyan,
        fontsize=12,
        fontweight="bold"
    )

    fig.text(
        0.08, 0.12,
        f"Maximum bending moment: {moment / 1000:.3f} kN·m",
        color=text,
        fontsize=11
    )

    fig.text(
        0.08, 0.07,
        f"E = {E_GPa:g} GPa  |  I = {I_m4:.3e} m⁴",
        color=muted,
        fontsize=10
    )

    fig.text(
        0.92, 0.17,
        r"$\delta_{max}=\frac{PL^3}{48EI}$",
        color=text,
        fontsize=16,
        ha="right"
    )

    warning = (
        "Small-deflection assumptions may not hold."
        if delta / L > 0.02
        else "Illustrative deformation, not to scale."
    )

    fig.text(
        0.92, 0.03,
        warning,
        color=muted,
        fontsize=9,
        ha="right"
    )

    fig.savefig(
        save_path,
        facecolor=bg
    )

    fig.clear()

    return save_path
