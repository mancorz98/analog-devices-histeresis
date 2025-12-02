from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Tuple

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pydwf import (
    AnalogIn,
    AnalogOut,
    DwfAcquisitionMode,
    DwfAnalogInFilter,  # noqa
    DwfAnalogInTriggerType,
    DwfAnalogOutFunction,
    DwfAnalogOutIdle,
    DwfAnalogOutNode,  # noqa
    DwfDevice,
    DwfEnumConfigInfo,
    DwfLibrary,
    DwfState,
    DwfTriggerSlope,
    DwfTriggerSource,
)
from pydwf.utilities import openDwfDevice  # noqa

from analog_output_node_utilities import (
    AnalogOutNodeSettings,  # noqa
    get_analog_output_node_settings,
    set_analog_output_node_settings,
)

matplotlib.use("QT5Agg")


dwf = DwfLibrary()
print(dwf)


def create_plot(
    t: np.ndarray,
    predicted_samples: np.ndarray,
    input_samples: np.ndarray,
    Rs: float = 5.11,
    file_path: str = "temp.csv",
) -> None:
    # The "x" value goes from 0 to just under num_periods.
    cut = lambda x: x[1:]

    t = cut(t)
    input_samples = input_samples[:, 1:]
    predicted_samples = input_samples[0, :] + input_samples[1, :]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 10), layout="constrained")
    # plt.title(wv_function.name)
    # plt.xlim(-0.1, num_periods + 0.1)
    # plt.ylim(-1.5, 1.5)
    # plt.xlim(-1.5, 1.5)

    ax1.plot(t, predicted_samples, label="Forcing signal")
    ax1.plot(t, input_samples[0, :], label="$u_m$")
    # ax1.plot(t, input_samples[1, :] / Rs, label="i_m")
    ax3 = ax1.twinx()
    ax3.plot(t, input_samples[1, :] / Rs, label="i_m", color="tab:red")
    ax3.legend(loc="upper right")

    ax2.plot(
        input_samples[0, :],
        input_samples[1, :] / Rs,
        # ".",
        c="tab:blue",
        # s=1,
        label="$v-i$",
        # linestyle=None,
        alpha=0.5,
    )

    # for period_boundary in range(1, num_periods):

    for ax in (ax1, ax2):
        ax.axhline(0, c="gray", linestyle="--")
        ax.legend(loc="upper left")
        ax.grid()

    save_output(
        t, input_samples[0, :], input_samples[1, :] / Rs, predicted_samples, file_path
    )
    fig.savefig(file_path.replace(".csv", ".png"))
    # plt.show()


def device_info(analogIO):
    analogIO.reset()
    analogIO.status()
    (enableSetSupported, enableStatusSupported) = analogIO.enableInfo()
    enableGet = analogIO.enableGet()
    enableStatus = analogIO.enableStatus()
    print("analogIO.enableSet() supported ......... : {}".format(enableSetSupported))
    print("analogIO.enableStatus() supported ...... : {}".format(enableStatusSupported))
    print("analogIO.enableGet() ................... : {}".format(enableGet))
    print("analogIO.enableStatus() ................ : {}".format(enableStatus))

    analogIO.status()  # Request status update of all channels.

    channel_count = analogIO.channelCount()
    print("The Analog I/O device has {} channels:".format(channel_count))
    print()

    for channel_index in range(channel_count):
        channel_name = analogIO.channelName(channel_index)
        node_count = analogIO.channelInfo(channel_index)  # Count number of nodes.
        print(
            "Channel #{} ({} of {} channels) named {} has {} nodes:".format(
                channel_index,
                channel_index + 1,
                channel_count,
                channel_name,
                node_count,
            )
        )
        print()

        for node_index in range(node_count):
            node_name = analogIO.channelNodeName(channel_index, node_index)
            node_info = analogIO.channelNodeInfo(channel_index, node_index)
            node_set_info = analogIO.channelNodeSetInfo(channel_index, node_index)
            node_get = analogIO.channelNodeGet(channel_index, node_index)
            node_status_info = analogIO.channelNodeStatusInfo(channel_index, node_index)
            node_status = analogIO.channelNodeStatus(channel_index, node_index)
            print(
                "    node #{} ({} of {}):".format(
                    node_index, node_index + 1, node_count
                )
            )
            print("        node_name ............. {}".format(node_name))
            print("        node_info ............. {}".format(node_info))
            print("        node_set_info ......... {}".format(node_set_info))
            print("        node_get .............. {}".format(node_get))
            print("        node_status_info ...... {}".format(node_status_info))
            print("        node_status ........... {}".format(node_status))
            print()


@dataclass
class Config:
    freq: float = 10
    amp: float = 1.5
    periods: int = 120
    analog_function: DwfAnalogOutFunction = DwfAnalogOutFunction.RampUp
    channels: Tuple[int, int] = (0, 1)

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
        return f"temp_{self.freq}_{self.amp}_{self.analog_function.name}.csv"


def configure_analogin(analog_in: AnalogIn, input_capture_duration: float):
    for i in range(analog_in.channelCount()):
        analog_in.channelEnableSet(i, True)
        # analog_in.channelFilterSet(i, DwfAnalogInFilter.Decimate)
        analog_in.channelRangeSet(i, 2.0)
        analog_in.acquisitionModeSet(DwfAcquisitionMode.Record)
        analog_in.triggerSourceSet(DwfTriggerSource.PC)
        analog_in.triggerTypeSet(DwfAnalogInTriggerType.Edge)
        analog_in.triggerConditionSet(DwfTriggerSlope.Rise)
        analog_in.recordLengthSet(input_capture_duration)
        analog_in.triggerPositionSet(0.0 * input_capture_duration)
        # analog_in.stat


def configure_analogout(analog_out: AnalogOut, config: Config) -> AnalogOutNodeSettings:
    symmetry_setpoint = 50
    analog_out.reset(-1)
    set_analog_output_node_settings(
        analog_out,
        0,
        DwfAnalogOutNode.Carrier,
        enable=True,
        func=config.analog_function,
        frequency=config.freq,
        amplitude=config.amp,
        offset=0.0,
        symmetry=symmetry_setpoint,
        phase=0.0,
    )
    carrier_settings = get_analog_output_node_settings(
        analog_out, 0, DwfAnalogOutNode.Carrier
    )

    analog_out.idleSet(0, DwfAnalogOutIdle.Disable)
    analog_out.triggerSourceSet(0, DwfTriggerSource.PC)

    analog_out.configure(0, True)
    print(carrier_settings)
    return carrier_settings


def extrac_record_data(
    analog_in: AnalogIn,
    samples: int,
    channels: tuple = (0, 1),
) -> np.ndarray:
    return np.array([analog_in.statusData(channel, samples) for channel in channels])


def save_output(
    t: np.ndarray,
    i_m: np.ndarray,
    v_m: np.ndarray,
    v: np.ndarray,
    path: str = "temp.csv",
) -> None:
    # print(t.tolist())
    df = pd.DataFrame([])
    df["t"] = t
    df["i_m"] = i_m
    df["v_m"] = v_m
    df["v"] = v

    df.to_csv(path)


from numba import njit


@njit
def expand_array(arr: np.ndarray, new_data: np.ndarray) -> np.ndarray:
    return np.hstack([arr, new_data])


def form_memristor(
    device: DwfDevice,
    folder: Path,
    config: Config = Config(),
):
    analog_out = device.analogOut
    analog_in = device.analogIn
    print(f"{type(analog_in)}=")
    analog_in.reset()

    carrier_settings = configure_analogout(analog_out, config)

    analog_in.reset()
    analog_in.frequencySet(config.fs)
    input_frequency = analog_in.frequencyGet()

    input_capture_duration = config.capture_duration
    record_length = config.record_length

    configure_analogin(
        analog_in=analog_in, input_capture_duration=input_capture_duration
    )
    smpl_arr = np.empty((len(config.channels), 1))
    analog_in.configure(False, True)  # Start acquisition sequence.

    while True:
        status = analog_in.status(True)
        if status == DwfState.Armed:
            break

    device.triggerPC()
    # analog_out.reset(-1)

    while True:
        status = analog_in.status(True)
        (
            current_samples_available,
            current_samples_lost,
            current_samples_corrupted,
        ) = analog_in.statusRecord()
        if current_samples_corrupted != 0:
            print(f"current_samples_corrupted={current_samples_corrupted}")
        if current_samples_available != 0:
            smpl_arr = np.concatenate(
                [
                    smpl_arr,
                    extrac_record_data(
                        analog_in, current_samples_available, config.channels
                    ),
                ],
                axis=1,
            )

        # print(current_samples_lost)
        if status == DwfState.Done:
            time_of_first_sample = analog_in.triggerPositionStatus()
            # print(time_of_first_sample)
            print(f"{time_of_first_sample=}")
            break

    analog_in.reset()
    analog_out.reset(-1)

    input_samples = smpl_arr
    # input_samples = analog_in.statusData(0, len(samples))

    print(f"{len(input_samples)=}")
    t = np.arange(
        start=time_of_first_sample,
        step=1 / input_frequency,
        stop=input_capture_duration,
    )
    input_samples = input_samples[:, : len(t)]
    t = t[: input_samples.shape[1]]

    predicted_samples = input_samples[0, :] + input_samples[1, :]
    create_plot(
        t,
        predicted_samples,
        input_samples,
        file_path=(FOLDER / config.file_path).__str__(),
    )


def maximize_analog_out_buffer_size(configuration_parameters):
    """Select the configuration with the highest possible analog out buffer size."""
    return configuration_parameters[DwfEnumConfigInfo.AnalogOutBufferSize]


FOLDER = Path("./single_mem_histeresis")
FOLDER.mkdir(exist_ok=True)
import gc
import time

with openDwfDevice(dwf, score_func=maximize_analog_out_buffer_size) as device:
    amps = np.arange(start=0.5, stop=1.8, step=0.25)
    freqs = np.arange(start=10, step=10, stop=110, dtype=int)
    freqs = np.hstack([np.array([1]), freqs])
    waves = [
        DwfAnalogOutFunction.Sine,
        # DwfAnalogOutFunction.Square,
        DwfAnalogOutFunction.Triangle,
        DwfAnalogOutFunction.RampUp,
        DwfAnalogOutFunction.RampDown,
        # DwfAnalogOutFunction.Pulse,
        DwfAnalogOutFunction.Trapezium,
        DwfAnalogOutFunction.SinePower,
    ]

    for amp, freq, wave in product(amps, freqs, waves):
        config = Config(amp=amp, freq=freq, analog_function=wave)
        print(config)
        form_memristor(device, config=config, folder=FOLDER)
        gc.collect()
        time.sleep(10)
        # break

    device_info(
        device.analogIO,
    )
    # form_memristor(device)
    # # form_memristor(device)
    # # form_memristor(device)
    # # form_memristor(device)
    # # form_memristor(device)
    # # form_memristor(device)
