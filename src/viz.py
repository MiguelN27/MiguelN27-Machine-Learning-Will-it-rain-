"""Chart style for the Weathery notebooks (not used by the app).

Colors come from contexts/DESIGN-weathery.md. The rain blue is a slightly more
saturated step of "Gauge water" (#2F6690), because #2F6690 reads as grey in charts
(checked with the dataviz skill's palette validator: #2468A6 + #D9A441 pass the
colorblind and normal-vision checks). Dry sun is low-contrast on white, so charts
that use it always carry a legend or axis labels.
"""
import matplotlib.pyplot as plt

RAIN = "#2468A6"    # rain / main series
DRY = "#D9A441"     # dry (only as a fill, never as text)
INK = "#22313F"     # titles
MUTED = "#5B6770"   # axis labels, ticks, captions
GRID = "#E3E8EC"    # hairline grid


def apply_style():
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "axes.titlecolor": INK,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "legend.frameon": False,
        "font.size": 9.5,
        "figure.dpi": 110,
    })
