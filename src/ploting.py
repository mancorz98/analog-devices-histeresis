from typing import List, Tuple

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure


def plot_data(
    t: np.ndarray,
    predicted_samples: np.ndarray,
    input_samples: np.ndarray,
    Rs: float = 5.11,
) -> Tuple[Figure, List[Axes]]:
    cut = lambda x: x[1:]

    t = cut(t)
    input_samples = input_samples[:, 1:]
    predicted_samples = input_samples[0, :] + input_samples[1, :]

    # Create figure
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(15, 5), layout="constrained", width_ratios=[0.6, 0.4]
    )

    # Plot on ax1
    ax1.plot(t, predicted_samples, label="Forcing signal")
    ax1.plot(t, input_samples[0, :], label="$u_m$")

    ax3: Axes = ax1.twinx()  # type: ignore
    ax3.plot(t, input_samples[1, :] / Rs, label="i_m", color="tab:red")
    ax3.legend(loc="upper right")

    # Plot on ax2
    ax2.scatter(
        input_samples[0, :],
        input_samples[1, :] / Rs,
        s=0.1,
        c="tab:blue",
        label="$v-i$",
        alpha=0.5,
    )

    # Format both axes
    for ax in (ax1, ax2):
        ax.axhline(0, c="gray", linestyle="--")
        ax.legend(loc="upper left")
        ax.grid()

    return fig, [ax1, ax2, ax3]
