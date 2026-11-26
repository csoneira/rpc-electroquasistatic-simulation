"""Generate a schematic K(r_R | r_S; V) profile plot."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.cm import ScalarMappable
import numpy as np


OUT = Path(__file__).with_name("k_kernel_schematic.pdf")

plt.rcParams.update({"font.size": 11, "mathtext.fontset": "dejavusans"})
fig, ax = plt.subplots(figsize=(7.0, 4.5))
fig.subplots_adjust(left=0.18, right=0.82, bottom=0.17, top=0.92)

# Four schematic RPC electrode surfaces.
x = np.linspace(0, 8.2, 500)
ax.axhspan(7, 8, color="#6fa8dc", alpha=0.24, zorder=0)
ax.axhspan(-1, 0, color="#6fa8dc", alpha=0.24, zorder=0)
for y_electrode in (8, 7, 0, -1):
    ax.plot(x, np.full_like(x, y_electrode), color="#555555", lw=1.5)

# Fixed source position and three illustrative kernels for different V states.
r_s = 3.0
x_r = np.linspace(0, 7, 900)
profiles = [
    (r"$V_{\rm high}$", 5.0, 0.5292, "#b8860b"),
    (r"$V_{\rm mid}$", 4.0, 0.2772, "#21918c"),
    (r"$V_{\rm low}$", 3.0, 0.126, "#482878"),
]
for label, peak, width, color in profiles:
    k_value = peak * np.exp(-0.5 * ((x_r - r_s) / width) ** 2)
    ax.plot(x_r, k_value, color=color, linewidth=2.3, label=label)

ax.set_xlim(0, 8.2)
ax.set_ylim(-1.5, 9.15)
ax.set_xlabel("")
ax.set_ylabel(
    r"$K(x_R\mid r_S;V)$"
    "\n"
    r"$[\mathrm{C\,m^{-2}\,particle^{-1}}]$"
)
ax.set_xticks([])
ax.set_yticks([])
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["bottom"].set_position(("data", 0))
ax.spines["left"].set_bounds(0, 8)
ax.text(4.1, -1.20, r"receiver coordinate $r_R$", ha="center", va="top")
# The upper electrode edge is also the source-coordinate axis; its short tick marks r_S.
ax.plot([0, 8.2], [8, 8], color="#222222", lw=1.7, zorder=3)
ax.plot([r_s, r_s], [8, 8.12], color="#222222", lw=1.3, clip_on=False)
ax.text(4.2, 8.68, "source coordinate", ha="center", va="bottom")
ax.text(r_s, 8.16, r"$r_S$", ha="center", va="bottom")
ax.text(6.35, 7.5, "RPC electrode", va="center", fontsize=9)
ax.text(6.35, -0.5, "RPC electrode", va="center", fontsize=9)
# Three ordered viridis-like colors: low V (purple), middle V (teal), high V (yellow-green).
cmap = ListedColormap(["#482878", "#21918c", "#b8860b"], name="voltage_scale")
cax = fig.add_axes([0.60, 0.535, 0.20, 0.05])
cbar = fig.colorbar(
    ScalarMappable(norm=BoundaryNorm([0, 1, 2, 3], cmap.N), cmap=cmap),
    cax=cax,
    orientation="horizontal",
    boundaries=[0, 1, 2, 3],
    spacing="uniform",
)
cbar.set_ticks([0.5, 1.5, 2.5])
cbar.set_ticklabels([r"$V_{\rm low}$", r"$V_{\rm mid}$", r"$V_{\rm high}$"])
cbar.outline.set_visible(False)
cbar.ax.tick_params(
    axis="x", which="both", bottom=False, top=False,
    length=0, pad=2, labelsize=8,
)
cbar.set_label("Voltage", labelpad=8, fontsize=9)
cbar.ax.xaxis.set_label_position("top")

fig.savefig(OUT, bbox_inches="tight")
print(OUT)
