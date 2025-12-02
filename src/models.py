import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Tuple, Union

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from pydantic import BaseModel, ConfigDict, Field
from pydwf import (
    DwfAnalogOutFunction,
)


def save_output(
    t: np.ndarray,
    i_m: np.ndarray,
    v_m: np.ndarray,
    v: np.ndarray,
    path: Union[str, Path] = "temp.csv",
) -> None:
    # print(t.tolist())
    df = pd.DataFrame([])
    df["t"] = t
    df["i_m"] = i_m
    df["v_m"] = v_m
    df["v"] = v

    df.to_csv(path)


@dataclass
class Config:
    freq: float = 10
    amp: float = 1.5
    periods: int = 120
    analog_function: DwfAnalogOutFunction = DwfAnalogOutFunction.RampUp
    channels: Tuple[int, int] = (0, 1)
    Rs: float = 5.11

    @property
    def fs(self) -> float:
        return round(self.freq * 1000)

    @property
    def capture_duration(self) -> float:
        return self.periods / self.freq

    @property
    def record_length(self) -> float:
        return int(self.capture_duration * self.fs)

    @property
    def file_path(self) -> str:
        return (
            f"temp_{self.Rs:.2f}_{self.freq}_{self.amp}_{self.analog_function.name}.csv"
        )

    @classmethod
    def from_gui(
        cls, freq: float, amp: float, analog_function: str, Rs: float = 5.11
    ) -> "Config":
        return cls(
            freq=freq,
            amp=amp,
            analog_function=DwfAnalogOutFunction[analog_function],
            Rs=Rs,
        )


class FileSaver(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)  # Pydantic v2 syntax

    file: Path
    fig: Figure
    time: np.ndarray
    predicted_samples: np.ndarray
    input_samples: np.ndarray
    Rs: float = 5.11
    counter: int = Field(default_factory=lambda: int(time.time()))
    folder: Path = Path("output")

    def model_post_init(self, __context: Any) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        self.file = self.folder / self.file.name
        self.file.parent.mkdir(parents=True, exist_ok=True)

    @property
    def path(self) -> Path:
        return self.file.with_stem(f"{self.file.stem}_{self.counter}")

    def save(self):
        """Save without the button axes"""
        print("Saved")

        self.fig.savefig(self.path.with_suffix(".png"))  # type: ignore

        print(f"Saved as {self.file.stem}_{self.counter}.png")

    def save_data(self):
        save_output(
            self.time,
            self.input_samples[0, :] ,
            self.input_samples[1, :] / self.Rs,
            self.predicted_samples,
            self.path.with_suffix(".csv"),
        )

    def decline(self):
        print("Declined")
