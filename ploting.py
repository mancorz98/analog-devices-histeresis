from pathlib import Path
from typing import List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scienceplots  # noqa
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from pydantic import BaseModel, Field

plt.style.use(["science", "ieee", "grid"])
FOLDER = Path("./mem1")
OUTPUT_FOLDER = FOLDER / "hysteresis_plots"
OUTPUT_FOLDER.mkdir(exist_ok=True)


class FileMeta(BaseModel):
    amp: float = Field(..., description="Amplitude of the signal")
    freq: float = Field(..., description="Frequency of the signal")
    Rs: float = Field(..., description="Series resistance in kOhm")
    analog_function: str = Field(..., description="Type of analog function used")
    timestamp: int = Field(..., description="Timestamp of the data recording")
    file_path: Path = Field(..., description="Path to the data file")

    @classmethod
    def from_filename(cls, file_path: Path) -> "FileMeta":
        parts = file_path.stem.split("_")
        return cls(
            Rs=float(parts[1]),
            freq=float(parts[2]),
            amp=float(parts[3]),
            analog_function=parts[4],
            timestamp=int(parts[5]) if len(parts) > 5 else -1,
            file_path=file_path,
        )


def load_data(file_path: Path, file_meta: FileMeta) -> pd.DataFrame:
    df = pd.read_csv(file_path)
    df.set_index("t", inplace=True)
    df = df.loc[np.all(np.isfinite(df.values), axis=1), :]
    df = df.loc[(df["v_m"].abs() <= file_meta.amp * 1.2) & (df["i_m"].abs() <=(file_meta.amp / file_meta.Rs) * 1.2), :]
    df.index = df.index - df.index[0]
    return df


def plot_data(df: pd.DataFrame, meta: FileMeta) -> Tuple[Figure, List[Axes]]:
    # plt.plot(df["v_m"], color="tab:blue", ls="-")
    # ax = plt.gca()
    # plt.plot(df["i_m"], color="tab:orange", ls="-")
    # plt.show()
    fig, ax = plt.subplots(1, 1, layout="constrained")
    ax.scatter(
        df["v_m"],
        df["i_m"],
        s=1,
        lw=0,
        c="tab:blue",
        label="$v_m - i_m$",
        alpha=0.1,
    )
    ax.set_ylabel("$i_m$ (mA)")
    ax.set_xlabel("$v_m$ (V)")
    ax.legend(loc="upper left")
    ax.set_title(
        f"Memristor I-V Characteristic\n"
        f"Amp.: {meta.amp} V, Freq.: {meta.freq} Hz, Rs: {meta.Rs} k$\\mathrm{{\\Omega}}$, Type: {meta.analog_function}"
    )
    return fig, [ax]





def main():
    for file in FOLDER.glob("*.csv"):
        meta = FileMeta.from_filename(file)
        df = load_data(file, meta)
        fig, axes = plot_data(df, meta)
        fig.savefig(
            OUTPUT_FOLDER / f"{file.stem}.pdf",  # type: ignore
            bbox_inches="tight",
        )
        plt.close("all")


if __name__ == "__main__":
    main()
