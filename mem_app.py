import signal
import sys
from pathlib import Path
from typing import Optional

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg  # type: ignore
from matplotlib.figure import Figure
from PyQt5.QtCore import QRegExp, QTimer
from PyQt5.QtGui import QRegExpValidator
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QErrorMessage,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.ad_device import OsciloscopeManager
from src.models import Config, FileSaver
from src.ploting import plot_data

matplotlib.use("Qt5Agg")


class CustomDialog(QDialog):
    def __init__(
        self, file_saver: Optional["FileSaver"] = None, parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self.file_saver = file_saver

        self.setWindowTitle("HELLO!")

        QBtn = QDialogButtonBox.Ok | QDialogButtonBox.Cancel

        self.buttonBox = QDialogButtonBox(QBtn)
        self.buttonBox.accepted.connect(self.accept)
        self.buttonBox.rejected.connect(self.reject)

        layout = QVBoxLayout()
        message = QLabel(
            f"Plot will be saved at: {self.file_saver.path}. Continue?"
            if self.file_saver
            else "No file saver provided."
        )
        layout.addWidget(message)
        layout.addWidget(self.buttonBox)
        self.setLayout(layout)

    def accept(self) -> None:
        self.file_saver.save() if self.file_saver else None
        self.file_saver.save_data() if self.file_saver else None
        return super().accept()


class PlotWindow(QMainWindow):
    def __init__(
        self,
        osciloscope: Optional["OsciloscopeManager"] = None,
    ):
        super().__init__()
        self.config: Optional[Config] = None
        self.filesaver = None
        self.osciloscope = osciloscope

        self.setWindowTitle("Plot Viewer")
        self.setGeometry(100, 100, 1200, 400)

        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QHBoxLayout(central_widget)

        # Create canvas with empty figure initially

        primary_layout = self._create_menu()
        layout.addLayout(primary_layout)

        self.canvas = FigureCanvasQTAgg(Figure(figsize=(8, 6)))
        layout.addWidget(self.canvas)

    def _create_menu(self) -> QVBoxLayout:
        primary_layout = QVBoxLayout()

        # Create button layout
        button_layout = QHBoxLayout()

        # Create buttons
        self.decline_btn = QPushButton("Measure")
        self.accept_btn = QPushButton("Save Plot")

        # Style buttons
        self.decline_btn.setMinimumSize(100, 40)
        self.accept_btn.setMinimumSize(100, 40)

        # Connect buttons
        self.decline_btn.clicked.connect(self.decline)
        self.accept_btn.clicked.connect(self.save)

        # Add buttons to layout
        button_layout.addWidget(self.decline_btn)
        button_layout.addWidget(self.accept_btn)

        primary_layout.addLayout(button_layout)
        input_layout = QVBoxLayout()
        input_layout.addStretch()

        self.frequency_input = QLineEdit("100")
        self.amplitude_input = QLineEdit("1.5")
        self.rs_input = QLineEdit("5.11")

        self.settings_list = QComboBox()
        list_label = QLabel("Select Waveform Type:")
        self.settings_list.addItems(
            [
                "Sine",
                "Square",
                "Triangle",
                "RampUp",
                "RampDown",
                "Pulse",
                "Trapezium",
                "SinePower",
            ]
        )
        self.save_btn = QPushButton("Save Settings")
        self.save_btn.clicked.connect(self.save_settings)
        reg_ex = QRegExp("[0-9]+.?[0-9]{,2}")
        self.frequency_input.setValidator(
            QRegExpValidator(reg_ex, self.frequency_input)
        )
        self.amplitude_input.setValidator(
            QRegExpValidator(reg_ex, self.amplitude_input)
        )
        self.rs_input.setValidator(QRegExpValidator(reg_ex, self.rs_input))

        # self.amplitude_input.setMaxLength(8)
        # self.frequency_input.setMaxLength(8)
        input_layout.addWidget(QLabel("Set Frequency (Hz):"))
        input_layout.addWidget(self.frequency_input)
        input_layout.addWidget(QLabel("Set Amplitude (V):"))
        input_layout.addWidget(self.amplitude_input)
        input_layout.addWidget(QLabel("Set Rs (kΩ):"))
        input_layout.addWidget(self.rs_input)
        input_layout.addWidget(list_label)
        input_layout.addWidget(self.settings_list)
        input_layout.addWidget(self.save_btn)
        primary_layout.addLayout(input_layout)
        primary_layout.addStretch(10)
        return primary_layout

    def save(self):
        if self.filesaver is None:
            error_dialog = QErrorMessage(self)
            error_dialog.showMessage("No file saver available.")
            return
        dlg = CustomDialog(self.filesaver, self)
        dlg.exec()

        # self.close()

    def decline(self):
        if self.config is not None and self.osciloscope is not None:
            t, predicted_samples, input_samples = self.osciloscope.get_measurements()
            fig, _ = plot_data(
                t,
                predicted_samples,
                input_samples,
                Rs=self.config.Rs,
            )
            self.filesaver = FileSaver(
                file=Path(self.config.file_path),
                fig=fig,
                time=t,
                predicted_samples=predicted_samples,
                input_samples=input_samples,
                Rs=self.config.Rs,
            )
            self.update_figure(fig)
        else:
            error_dialog = QErrorMessage(self)
            error_dialog.showMessage("Osciloscope not configured.")
            return
        # self.close()

    def update_figure(self, fig: Figure):
        # Remove old canvas
        layout = self.canvas.parent().layout()  # type: ignore
        layout.removeWidget(self.canvas)
        self.canvas.deleteLater()  # type: ignore

        # Create new canvas with new figure
        self.canvas = FigureCanvasQTAgg(fig)
        layout.addWidget(self.canvas)

    def save_settings(self) -> None:
        freq_text = self.frequency_input.text()
        amp_text = self.amplitude_input.text()
        wave_type = self.settings_list.currentText()
        rs_text = self.rs_input.text()
        print(f"Wave Type: {wave_type}")

        try:
            frequency = float(freq_text)
            amplitude = float(amp_text)
            Rs = float(rs_text)
            print(f"Frequency: {frequency}, Amplitude: {amplitude}, Rs: {Rs}")

            config = Config.from_gui(frequency, amplitude, wave_type, Rs=Rs)
            if config == self.config:
                print("Settings unchanged.")
                return

            self.config = config
            if self.osciloscope is not None:
                self.osciloscope.configure(self.config)
            print(f"Selected Waveform Type: {wave_type}")
            print(f"Config: {self.config}")
            # Here you can add code to apply these settings to your device
        except ValueError:
            print(
                "Invalid input. Please enter numeric values for frequency and amplitude."
            )

    def close(self) -> bool:
        self.osciloscope.close() if self.osciloscope else None
        self.filesaver = None
        return super().close()

    def closeEvent(self, event):
        """Handle window close event properly"""
        try:
            # Stop osciloscope
            if self.osciloscope and hasattr(self.osciloscope, "close"):
                self.osciloscope.close()

            # Close matplotlib figure properly
            if self.canvas and self.canvas.figure:
                plt.close(self.canvas.figure)

            # Clear references
            self.filesaver = None
            self.canvas = None

            event.accept()
        except Exception as e:
            print(f"Error in closeEvent: {e}")
            event.accept()


FOLDER = Path("./temp_memristor_data/")
FOLDER.mkdir(exist_ok=True)


def signal_handler(app: QApplication, window: QMainWindow, osciloscope, sig, frame):
    print("\nCtrl+C pressed, exiting...")
    osciloscope.close()
    app.quit()


def main():
    app = QApplication(sys.argv)

    osciloscope = OsciloscopeManager()
    window = PlotWindow(osciloscope=osciloscope)

    # Set signal handler in main thread
    signal.signal(
        signal.SIGINT,
        lambda sig, frame: signal_handler(app, window, osciloscope, sig, frame),
    )

    # Timer allows Python to process signals
    timer = QTimer()
    timer.timeout.connect(lambda: None)
    timer.start(100)

    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
