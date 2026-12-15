# DC Motor Vibration Analysis Using STM32F411 and Python

A prototype for acquiring vibration-related analog samples from a piezoelectric sensor using an STM32F411CEU6 microcontroller and visualising the incoming data in a Python dashboard.

## Project overview

The STM32 firmware samples the sensor signal through the ADC and transmits four-digit ADC readings over USART2. A Python application reads the serial stream and displays a live time-domain waveform, an FFT frequency spectrum, and calculated signal parameters.

## Main features

- STM32F411CEU6 firmware using direct register-level peripheral configuration.
- ADC1 channel 0 input on PA0.
- TIM2-based nominal 1 kHz sampling trigger.
- USART2 serial transmission at 115200 baud.
- Python serial data acquisition using PySerial.
- Live waveform and FFT visualisation using Matplotlib and NumPy.
- Time-domain values: peak amplitude, peak-to-peak, RMS, crest factor, minimum, maximum, mean and standard deviation.
- Frequency-domain values: dominant frequency, significant frequency range and FFT resolution.
- Dashboard keyboard controls: `P` pause/resume display, `1` select sensor-unmounted/motor-off label, `2` select sensor-mounted/motor-on label, `C` clear display, `Q` quit.

## Hardware

- STM32F411CEU6 development board
- Piezoelectric vibration sensor/module
- DC motor under test
- ST-LINK programmer/debugger
- USB-to-TTL serial adapter
- Jumper wires and breadboard

See [`Hardware/connections.md`](Hardware/connections.md) and the hardware photograph in `Hardware/`.

## Repository structure

```text
STM32-DC-Motor-Vibration-Analysis/
├── README.md
├── STM32_Firmware/
│   ├── .project
│   ├── .cproject
│   ├── STM32F411CEUX_FLASH.ld
│   ├── STM32F411CEUX_RAM.ld
│   ├── Src/
│   └── Startup/
├── Python_Dashboard/
│   ├── dashboard.py
│   └── requirements.txt
├── Hardware/
│   ├── connections.md
│   └── hardware_setup.webp
└── Results/
    └── dashboard_screenshot.webp
```

## Software requirements

- STM32CubeIDE (project metadata is included)
- Python 3
- Python packages listed in `Python_Dashboard/requirements.txt`

Install Python dependencies:

```bash
python -m pip install -r Python_Dashboard/requirements.txt
```

## How to run

### 1. Build and flash the firmware

1. Open STM32CubeIDE.
2. Import the existing project from the `STM32_Firmware` folder.
3. Build the project and flash it to the STM32F411CEU6 board using ST-LINK.
4. Connect USART2 TX (PA2) to the RX pin of a USB-to-TTL adapter and connect grounds.

### 2. Run the Python dashboard

1. Install the required Python packages.
2. Connect the USB-to-TTL adapter to the computer.
3. Open `Python_Dashboard/dashboard.py`.
4. Set `PORT` to the COM port assigned by your computer (the supplied script currently uses `COM6`).
5. Run:

```bash
python Python_Dashboard/dashboard.py
```

The serial baud rate is configured as 115200 in both firmware and dashboard.

## Sampling and signal-processing configuration

The current source configures a nominal sample rate of 1000 samples/second, a 256-sample FFT window, a 500-sample waveform display buffer, a 12-bit ADC range and a 3.3 V reference used for displayed voltage conversions.

## Results

See `Results/dashboard_screenshot.webp` for an example dashboard view.

## Notes and limitations

- The firmware assumes the STM32 clock is running from the 16 MHz HSI clock with the expected APB clock configuration. Confirm the clock configuration if adapting the firmware.
- The dashboard's COM port is computer-specific; change `PORT` before running on another PC.
- The labels selected with keys `1` and `2` are operator-selected display labels; they do not automatically detect the physical condition.
- The displayed voltage values are conversions from ADC counts using the configured 3.3 V reference.
- This repository documents the supplied prototype implementation. Further calibration and validation are needed before using the measurements for formal machine-condition diagnosis.

## Author

Srushti Shinde, Vishwakarma institute of technology pune, 
## Project Team

This project was developed collaboratively by a team of three Electronics and Telecommunication Engineering students.

1. **Srushti Shinde** – Team Member
2. **Sharavnmi Shalrushi** – Team Member
3. **Shruti Mahale** – Team Member

**Project Type:** Academic Group Project

**Project Duration:**&#x53;eptember 2026 – December 2026

