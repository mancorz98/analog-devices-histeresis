import time
from typing import Optional, Tuple

import numpy as np
from numba import njit
from pydwf import (
    AnalogIn,
    AnalogOut,
    DwfAcquisitionMode,
    DwfAnalogInTriggerType,
    DwfAnalogOutIdle,
    DwfAnalogOutNode,
    DwfDevice,
    DwfEnumConfigInfo,
    DwfLibrary,
    DwfState,
    DwfTriggerSlope,
    DwfTriggerSource,
)
from pydwf.utilities import openDwfDevice

from analog_output_node_utilities import (
    AnalogOutNodeSettings,
    get_analog_output_node_settings,
    set_analog_output_node_settings,
)

from .models import Config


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


def configure_analogin(
    analog_in: AnalogIn,
    input_capture_duration: float,
    fs: Optional[float] = None,
    m_range: float = 2.0,
) -> None:
    for i in range(analog_in.channelCount()):
        analog_in.channelEnableSet(i, True)
        # analog_in.channelFilterSet(i, DwfAnalogInFilter.Decimate)
        analog_in.channelRangeSet(i, m_range)
        # CRITICAL: Small delay after enabling all channels
    time.sleep(0.1)  # 50ms for analog frontend settling

    analog_in.acquisitionModeSet(DwfAcquisitionMode.Record)
    analog_in.triggerSourceSet(DwfTriggerSource.PC)
    analog_in.triggerTypeSet(DwfAnalogInTriggerType.Edge)
    analog_in.triggerConditionSet(DwfTriggerSlope.Rise)
    analog_in.recordLengthSet(input_capture_duration)
    analog_in.triggerPositionSet(0.0 * input_capture_duration)
    if fs is not None:
        analog_in.frequencySet(fs)
    # analog_in.stat


def configure_analogout(analog_out: AnalogOut, config: Config) -> AnalogOutNodeSettings:
    symmetry_setpoint = 50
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
    print(carrier_settings)
    return carrier_settings


def extrac_record_data(
    analog_in: AnalogIn,
    samples: int,
    channels: tuple = (0, 1),
) -> np.ndarray:
    return np.array([analog_in.statusData(channel, samples) for channel in channels])


@njit
def expand_array(arr: np.ndarray, new_data: np.ndarray) -> np.ndarray:
    return np.hstack([arr, new_data])


def maximize_analog_out_buffer_size(configuration_parameters):
    """Select the configuration with the highest possible analog out buffer size."""
    return configuration_parameters[DwfEnumConfigInfo.AnalogOutBufferSize]


class OsciloscopeManager:
    def __init__(self, device: Optional[DwfDevice] = None):
        dwf = DwfLibrary()
        if device is None:
            self.device = openDwfDevice(dwf, score_func=maximize_analog_out_buffer_size)
        else:
            self.device = device

        self.analog_out = self.device.analogOut
        self.analog_in = self.device.analogIn

    def configure(self, config: Config) -> None:
        self.config = config
        self.analog_in.reset()
        self.analog_out.reset(-1)
        configure_analogin(
            self.analog_in,
            config.capture_duration,
            fs=config.fs,
            m_range=config.amp * 1.1,
        )
        carier_settings = configure_analogout(self.analog_out, config)
        self.analog_in.configure(False, False)
        self.analog_out.configure(0, False)

    def get_measurements(
        self,
    ) -> Tuple[
        np.ndarray[np.float64, np.dtype[np.float64]],
        np.ndarray[np.float64, np.dtype[np.float64]],
        np.ndarray[np.float64, np.dtype[np.float64]],
    ]:
        if self.config is None:
            raise ValueError("OsciloscopeManager not configured yet.")

        self.analog_in.configure(False, True)  # Start acquisition sequence.
        self.analog_out.configure(0, True)

        smpl_arr = np.empty((len(self.config.channels), 1))
        input_frequency = self.analog_in.frequencyGet()
        input_capture_duration = self.config.capture_duration

        while True:
            in_status = self.analog_in.status(True)
            out_status = self.analog_out.status(0)
            if in_status == DwfState.Armed and out_status == DwfState.Armed:
                break

        self.device.triggerPC()

        while True:
            status = self.analog_in.status(True)
            (
                current_samples_available,
                current_samples_lost,
                current_samples_corrupted,
            ) = self.analog_in.statusRecord()
            if current_samples_corrupted != 0:
                print(f"current_samples_corrupted={current_samples_corrupted}")
            if current_samples_available != 0:
                smpl_arr = np.concatenate(
                    [
                        smpl_arr,
                        extrac_record_data(
                            self.analog_in,
                            current_samples_available,
                            self.config.channels,
                        ),
                    ],
                    axis=1,
                )

            if status == DwfState.Done:
                time_of_first_sample = self.analog_in.triggerPositionStatus()
                print(f"{time_of_first_sample=}")
                break

        input_samples = smpl_arr
        self.analog_out.configure(0, False)
        self.analog_in.configure(False, False)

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
        return t, predicted_samples, input_samples

    def close(self):
        self.device.close()
