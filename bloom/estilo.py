"""Tema visual de todos los graficos del proyecto."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

BORGONA, MARINO, LILA, ROSA = "#7A1F3D", "#1F2A44", "#9B86C9", "#D98BA3"
CAFE, ORO, MALVA, AZUL_POLVO, SALVIA = "#8B6B4E", "#C9A96E", "#B5838D", "#8FA7C6", "#8FB39A"
PERLA, BEIGE, ROSA_BEBE, LILA_BEBE, NEGRO = "#FBF7F2", "#EFE4D6", "#F4C7D3", "#DCCFF2", "#1A1514"
PALETA = [BORGONA, MARINO, LILA, ROSA, CAFE, ORO, AZUL_POLVO, SALVIA, MALVA]
ALGO_COLOR = {"qlearning": BORGONA, "sarsa": MARINO, "esarsa": LILA, "dynaq": ROSA, "td0": CAFE,
              "reglas": CAFE, "reglas_ts": ORO, "aleatorio": AZUL_POLVO, "silencio": "#B8AEA6",
              "codicioso": ORO, "primero_libre": CAFE}
CMAP_ROSA = LinearSegmentedColormap.from_list("bloom_rosa", [PERLA, ROSA_BEBE, ROSA, BORGONA, "#3E0E20"])
CMAP_LILA = LinearSegmentedColormap.from_list("bloom_lila", [PERLA, LILA_BEBE, LILA, MARINO])
CMAP_DIV = LinearSegmentedColormap.from_list("bloom_div", [MARINO, AZUL_POLVO, PERLA, ROSA, BORGONA])


def aplicar():
    matplotlib.rcParams.update({
        "figure.facecolor": PERLA, "axes.facecolor": "#FFFDFB", "savefig.facecolor": PERLA,
        "axes.edgecolor": "#D9CBBE", "axes.labelcolor": NEGRO, "text.color": NEGRO,
        "xtick.color": "#5A4A44", "ytick.color": "#5A4A44", "axes.grid": True, "grid.color": "#EFE6DC",
        "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
        "font.family": "serif", "font.serif": ["DejaVu Serif"], "axes.titlesize": 12.5,
        "axes.titleweight": "bold", "axes.titlecolor": BORGONA, "axes.labelsize": 10.5,
        "legend.frameon": False, "figure.titlesize": 14, "figure.titleweight": "bold",
        "axes.prop_cycle": matplotlib.cycler(color=PALETA), "figure.dpi": 100,
    })


def nota(ax, texto, x=0.98, y=0.96, ha="right"):
    """Anotacion estadistica sobre la figura."""
    ax.text(x, y, texto, transform=ax.transAxes, ha=ha, va="top", fontsize=8.5,
            bbox=dict(boxstyle="round,pad=0.4", fc="#FFFFFF", ec=ROSA, alpha=0.92))


aplicar()
