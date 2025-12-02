# Project "analog_devices"

## Short description
The repository contains tools for measuring and visualizing analog signals (including a GUI interface for performing measurements using an oscilloscope/input devices, as well as helper scripts for data analysis and storage). The project is used for experiments with memories (memristors) and for generating/analyzing waveforms.

## Main features
- Simple GUI interface for waveform configuration and measurement recording (`mem_app.py`).
- Helper modules for plotting and data saving (`ploting.py`, `analog_output_node_utilities.py`).
- A set of experimental sample data in the directories `temp_memristor_data`, `double_mem_histeresis`, `single_mem_histeresis`.
- Integration with modules in `src/` (oscilloscope manager, configuration models, etc.).

## Requirements
- Python 3.8+ (recommended 3.9/3.10)
- Python libraries:
  - `PyQt5` (GUI)
  - `matplotlib` (plotting)
  - `numpy` (numerical computations)
  - `pandas` (optional, data analysis)
  - `pydwf` (optional — if using Digilent WaveForms)

## Installation (quick start)
1. Create and activate a virtual environment (recommended):

    ```zsh
    python3 -m venv .venv
    source .venv/bin/activate
    ```

2. Install required packages (example):

    ```zsh
    python3 -m pip install --upgrade pip
    python3 -m pip install PyQt5 matplotlib numpy pandas pydwf
    ```

## Running
- GUI (interactive window for measurements and saving plots):

    ```zsh
    python3 mem_app.py
    ```

- Scripts and data analysis: depending on your needs, run `main.py` or other helper modules. `ploting.py` contains the `plot_data` function used for plotting.

## Repository structure
- `mem_app.py` — main GUI application file: waveform configuration, measurement execution, saving plots.
- `main.py` — helper script / entry point (may contain experimental utilities; check it before use).
- `ploting.py` — functions for plotting and formatting graphs.
- `analog_output_node_utilities.py` — helper tools for generating signals/controlling analog output.
- `temp.csv` — sample (temporary) data file.
- `temp_memristor_data/` — directory for measurement logs (auto-created by `mem_app.py`).
- `double_mem_histeresis/`, `single_mem_histeresis/` — sets of sample measurements/experiments.
- `src/` — project sources: modules integrating devices (e.g. `src/ad_device.py`, `src/models.py`).

## Data storage and handling
Measurement files are stored in directories with names describing the configuration (e.g., `temp_1_0.5_Sine.csv`). The `mem_app.py` application creates/uses the directory `temp_memristor_data/` to store plots and raw data.

## Notes for running on macOS
- The first GUI launch may require granting permissions for GUI libraries (PyQt5).  
- If you encounter errors related to the matplotlib backend, ensure that the backend used is `Qt5Agg` (this is explicitly set in `mem_app.py`).

## Further development and testing
- If you plan to extend the project, add a `requirements.txt` or `pyproject.toml` with dependencies.
- Consider adding test scripts and example run scenarios in the `tests/` directory.

## Contact and collaboration
If you want me to refine the README (e.g., add example function calls from `src/`, a full dependency list, or automated installation scripts), let me know — I can add that.

## License
No explicit license in the repository — by default the code is private.  
Add a `LICENSE` file if you want to make the project public and choose licensing conditions.
