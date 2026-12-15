import serial
import matplotlib.pyplot as plt
import numpy as np
import time
from collections import deque
from matplotlib.gridspec import GridSpec

# =====================================================
# 1. CONFIGURATION
# =====================================================

PORT = "COM6"
BAUD = 115200

SAMPLE_RATE = 1000
FFT_SIZE = 256
WAVEFORM_SIZE = 500

VREF = 3.3
ADC_MAX = 4095

UPDATE_INTERVAL = 0.03

# FFT amplitude threshold
# Only frequency components having at least 20%
# of the strongest FFT magnitude are considered.
FREQUENCY_THRESHOLD = 0.20

LOW_RAIL = 2
HIGH_RAIL = 4093

# =====================================================
# 2. DATA STORAGE
# =====================================================

waveform_data = deque(maxlen=WAVEFORM_SIZE)
fft_data = deque(maxlen=FFT_SIZE)

serial_buffer = bytearray()
sample_count = 0

ser = None
display_paused = False

condition_name = "CONDITION: NOT SELECTED"

# =====================================================
# 3. SERIAL DATA READER
# =====================================================

def read_serial_samples():

    global sample_count

    samples = []

    waiting = ser.in_waiting

    if waiting > 0:
        serial_buffer.extend(ser.read(waiting))

    while b"\n" in serial_buffer:

        line, _, remaining = serial_buffer.partition(b"\n")

        serial_buffer.clear()
        serial_buffer.extend(remaining)

        raw = line.strip()

        # Accept only four-digit ADC readings
        if len(raw) != 4 or not raw.isdigit():
            continue

        value = int(raw)

        if 0 <= value <= ADC_MAX:
            samples.append(value)
            sample_count += 1

    return samples

# =====================================================
# 4. SIGNAL ANALYSIS
# =====================================================

def analyze_signal(data):

    signal = np.asarray(data, dtype=float)

    # =========================================
    # REMOVE DC COMPONENT
    # =========================================

    signal_ac = signal - np.mean(signal)

    # =========================================
    # TIME-DOMAIN PARAMETERS
    # =========================================

    peak = np.max(np.abs(signal_ac))

    peak_to_peak = np.max(signal) - np.min(signal)

    rms = np.sqrt(np.mean(signal_ac ** 2))

    crest_factor = peak / rms if rms > 0 else 0.0

    maximum_adc = int(np.max(signal))
    minimum_adc = int(np.min(signal))

    mean_value = np.mean(signal)
    standard_deviation = np.std(signal)

    # =========================================
    # FFT CALCULATION
    # =========================================

    # Apply Hann window
    window = np.hanning(len(signal_ac))

    windowed_signal = signal_ac * window

    # Perform FFT
    fft_result = np.fft.rfft(windowed_signal)

    magnitude = np.abs(fft_result) / np.sum(window)

    if len(magnitude) > 2:
        magnitude[1:-1] *= 2

    # Calculate frequency bins
    frequencies = np.fft.rfftfreq(
        len(signal_ac),
        d=1.0 / SAMPLE_RATE
    )

    # Ignore DC component
    magnitude[0] = 0

    # =========================================
    # DOMINANT FREQUENCY
    # =========================================

    peak_index = np.argmax(magnitude)

    dominant_frequency = frequencies[peak_index]

    # =========================================
    # SIGNIFICANT FREQUENCY RANGE
    # =========================================

    # Find strongest FFT magnitude,
    # excluding DC component
    max_magnitude = np.max(magnitude[1:])

    if max_magnitude > 0:

        # Calculate amplitude threshold
        threshold = (
            max_magnitude * FREQUENCY_THRESHOLD
        )

        # Find frequency bins above threshold
        indices = np.where(
            magnitude[1:] >= threshold
        )[0] + 1

        if len(indices) > 0:

            # First significant frequency
            min_frequency = frequencies[indices[0]]

            # Last significant frequency
            max_frequency = frequencies[indices[-1]]

        else:

            min_frequency = 0.0
            max_frequency = 0.0

    else:

        threshold = 0.0
        min_frequency = 0.0
        max_frequency = 0.0

    # =========================================
    # ADC RAIL DETECTION
    # =========================================

    rail_count = np.count_nonzero(
        (signal <= LOW_RAIL) |
        (signal >= HIGH_RAIL)
    )

    # =========================================
    # RETURN RESULTS
    # =========================================

    return {
        "peak": peak,
        "p2p": peak_to_peak,
        "rms": rms,
        "crest": crest_factor,
        "max_adc": maximum_adc,
        "min_adc": minimum_adc,
        "mean": mean_value,
        "std": standard_deviation,
        "dominant": dominant_frequency,
        "min_freq": min_frequency,
        "max_freq": max_frequency,
        "threshold": threshold,
        "rail_count": rail_count,
        "frequencies": frequencies,
        "magnitude": magnitude
    }

# =====================================================
# 5. MAIN PROGRAM
# =====================================================

try:

    ser = serial.Serial(
        PORT,
        BAUD,
        timeout=0
    )

    time.sleep(1)

    ser.reset_input_buffer()

    print("========================================")
    print("       LIVE VIBRATION ANALYSIS")
    print("========================================")
    print("Serial Port:", PORT)
    print("Baud Rate:", BAUD)
    print("Sampling Rate:", SAMPLE_RATE, "Hz")
    print("FFT Size:", FFT_SIZE)
    print("Amplitude Threshold:",
          FREQUENCY_THRESHOLD * 100, "%")
    print("----------------------------------------")
    print("KEYBOARD CONTROLS")
    print("P : Pause / Resume")
    print("1 : Sensor unmounted, motor OFF")
    print("2 : Sensor mounted, motor ON")
    print("C : Clear graphs")
    print("Q : Quit")
    print("========================================")

    # =================================================
    # 6. DASHBOARD LAYOUT
    # =================================================

    plt.ion()

    fig = plt.figure(
        figsize=(17, 10),
        facecolor="#f4f6f9"
    )

    fig.canvas.manager.set_window_title(
        "Live Vibration Analysis Dashboard"
    )

    gs = GridSpec(
        2, 2,
        figure=fig,
        width_ratios=[2.15, 1],
        height_ratios=[1, 1],
        left=0.065,
        right=0.975,
        top=0.85,
        bottom=0.09,
        wspace=0.24,
        hspace=0.40
    )

    ax_wave = fig.add_subplot(gs[0, 0])
    ax_fft = fig.add_subplot(gs[1, 0])

    right_gs = gs[:, 1].subgridspec(
        3, 1,
        height_ratios=[4.5, 2.5, 3.0],
        hspace=0.42
    )

    ax_time = fig.add_subplot(right_gs[0, 0])
    ax_frequency = fig.add_subplot(right_gs[1, 0])
    ax_acquisition = fig.add_subplot(right_gs[2, 0])

    # =================================================
    # 7. DASHBOARD TITLE
    # =================================================

    fig.suptitle(
        "LIVE VIBRATION ANALYSIS SYSTEM",
        fontsize=20,
        fontweight="bold",
        y=0.97
    )

    fig.text(
        0.5,
        0.925,
        "STM32F411 | Piezoelectric Sensor | Real-Time Monitoring",
        ha="center",
        fontsize=11,
        color="dimgray"
    )

    condition_text = fig.text(
        0.5,
        0.885,
        condition_name,
        ha="center",
        fontsize=11,
        fontweight="bold",
        color="#245a9a"
    )

    # =================================================
    # 8. WAVEFORM GRAPH
    # =================================================

    waveform_line, = ax_wave.plot(
        [],
        [],
        linewidth=1.4
    )

    ax_wave.set_title(
        "LIVE VIBRATION WAVEFORM",
        fontsize=14,
        fontweight="bold"
    )

    ax_wave.set_xlabel("Time (ms)")
    ax_wave.set_ylabel("ADC Value")

    ax_wave.set_xlim(
        0,
        (WAVEFORM_SIZE - 1) * 1000 / SAMPLE_RATE
    )

    ax_wave.set_ylim(0, ADC_MAX)
    ax_wave.grid(True, alpha=0.3)

    # =================================================
    # 9. FFT GRAPH
    # =================================================

    fft_line, = ax_fft.plot(
        [],
        [],
        linewidth=1.4
    )

    ax_fft.set_title(
        "LIVE FFT FREQUENCY SPECTRUM",
        fontsize=14,
        fontweight="bold"
    )

    ax_fft.set_xlabel("Frequency (Hz)")
    ax_fft.set_ylabel("Amplitude (ADC)")

    ax_fft.set_xlim(0, SAMPLE_RATE / 2)
    ax_fft.set_ylim(0, 10)
    ax_fft.grid(True, alpha=0.3)

    dominant_line = ax_fft.axvline(
        0,
        linestyle="--",
        linewidth=1,
        visible=False
    )

    # =================================================
    # 10. PARAMETER PANEL
    # =================================================

    parameter_axes = [
        ax_time,
        ax_frequency,
        ax_acquisition
    ]

    for ax in parameter_axes:
        ax.set_facecolor("white")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")

    fig.text(
        0.79,
        0.875,
        "VIBRATION PARAMETERS",
        ha="center",
        fontsize=15,
        fontweight="bold"
    )

    time_text = ax_time.text(
        0.03, 0.98,
        "Waiting for data...",
        transform=ax_time.transAxes,
        fontsize=9.2,
        family="monospace",
        verticalalignment="top",
        linespacing=1.35
    )

    frequency_text = ax_frequency.text(
        0.03, 0.98,
        "Waiting for data...",
        transform=ax_frequency.transAxes,
        fontsize=9.2,
        family="monospace",
        verticalalignment="top",
        linespacing=1.4
    )

    acquisition_text = ax_acquisition.text(
        0.03, 0.98,
        "Waiting for data...",
        transform=ax_acquisition.transAxes,
        fontsize=9.2,
        family="monospace",
        verticalalignment="top",
        linespacing=1.4
    )

    ax_time.set_title(
        "TIME DOMAIN PARAMETERS",
        loc="left",
        fontsize=10,
        fontweight="bold",
        pad=5
    )

    ax_frequency.set_title(
        "FREQUENCY DOMAIN PARAMETERS",
        loc="left",
        fontsize=10,
        fontweight="bold",
        pad=5
    )

    ax_acquisition.set_title(
        "ACQUISITION INFORMATION",
        loc="left",
        fontsize=10,
        fontweight="bold",
        pad=5
    )

    # =================================================
    # 11. STATUS BAR
    # =================================================

    status_text = fig.text(
        0.07,
        0.035,
        "STATUS: WAITING FOR SENSOR DATA",
        fontsize=10,
        fontweight="bold"
    )

    sample_status = fig.text(
        0.72,
        0.035,
        "Samples Received: 0",
        fontsize=10
    )

    # =================================================
    # 12. KEYBOARD CONTROL FUNCTION
    # =================================================

    def on_key_press(event):

        global display_paused
        global condition_name

        key = (event.key or "").lower()

        # PAUSE / RESUME
        if key == "p":

            display_paused = not display_paused

            if display_paused:

                status_text.set_text(
                    "DISPLAY PAUSED - WAVEFORM AND PARAMETERS FROZEN"
                )

                status_text.set_color("#b35a00")

            else:

                status_text.set_text(
                    "STATUS: LIVE MONITORING"
                )

                status_text.set_color("black")

            fig.canvas.draw_idle()

        # CONDITION 1
        elif key == "1":

            condition_name = (
                "CONDITION 1: SENSOR UNMOUNTED | MOTOR OFF"
            )

            condition_text.set_text(condition_name)

            fig.canvas.draw_idle()

        # CONDITION 2
        elif key == "2":

            condition_name = (
                "CONDITION 2: SENSOR MOUNTED | MOTOR ON"
            )

            condition_text.set_text(condition_name)

            fig.canvas.draw_idle()

        # CLEAR DISPLAY
        elif key == "c":

            waveform_data.clear()
            fft_data.clear()

            waveform_line.set_data([], [])
            fft_line.set_data([], [])

            dominant_line.set_visible(False)

            time_text.set_text("Waiting for new samples...")
            frequency_text.set_text("Waiting for new samples...")
            acquisition_text.set_text("Waiting for new samples...")

            status_text.set_text(
                "DISPLAY CLEARED - COLLECTING NEW SAMPLES"
            )

            status_text.set_color("black")

            display_paused = False

            fig.canvas.draw_idle()

        # QUIT
        elif key == "q":

            plt.close(fig)

    fig.canvas.mpl_connect(
        "key_press_event",
        on_key_press
    )

    fig.text(
        0.5,
        0.005,
        "Keys: P = Pause/Resume | 1 = Unmounted | 2 = Mounted + Motor ON | C = Clear | Q = Quit",
        ha="center",
        fontsize=9,
        color="dimgray"
    )

    plt.show(block=False)

    last_update = time.monotonic()

    # =================================================
    # 13. CONTINUOUS ACQUISITION LOOP
    # =================================================

    while plt.fignum_exists(fig.number):

        # Always read serial data, even while paused.
        # This prevents the serial buffer from filling.

        new_samples = read_serial_samples()

        # Do not update displayed data while paused.
        if not display_paused:

            for value in new_samples:
                waveform_data.append(value)
                fft_data.append(value)

        now = time.monotonic()

        if (
            not display_paused
            and now - last_update >= UPDATE_INTERVAL
        ):

            # -----------------------------------------
            # LIVE WAVEFORM
            # -----------------------------------------

            if len(waveform_data) >= 2:

                waveform = np.asarray(
                    waveform_data,
                    dtype=float
                )

                time_axis = (
                    np.arange(len(waveform))
                    * 1000 / SAMPLE_RATE
                )

                waveform_line.set_data(
                    time_axis,
                    waveform
                )

                low = np.min(waveform)
                high = np.max(waveform)

                margin = max(
                    10,
                    (high - low) * 0.15
                )

                ax_wave.set_ylim(
                    max(0, low - margin),
                    min(ADC_MAX, high + margin)
                )

            # -----------------------------------------
            # FFT AND PARAMETERS
            # -----------------------------------------

            if len(fft_data) == FFT_SIZE:

                result = analyze_signal(fft_data)

                peak_mv = (
                    result["peak"] * VREF /
                    ADC_MAX * 1000
                )

                p2p_mv = (
                    result["p2p"] * VREF /
                    ADC_MAX * 1000
                )

                rms_mv = (
                    result["rms"] * VREF /
                    ADC_MAX * 1000
                )

                frequency_resolution = (
                    SAMPLE_RATE / FFT_SIZE
                )

                # FFT GRAPH
                fft_line.set_data(
                    result["frequencies"],
                    result["magnitude"]
                )

                ax_fft.set_ylim(
                    0,
                    max(
                        1,
                        np.max(result["magnitude"]) * 1.2
                    )
                )

                dominant_line.set_xdata([
                    result["dominant"],
                    result["dominant"]
                ])

                dominant_line.set_visible(True)

                # -------------------------------------
                # TIME-DOMAIN PARAMETERS
                # -------------------------------------

                time_text.set_text(
                    f"Peak Amplitude     : {result['peak']:8.2f} ADC\n"
                    f"                   {peak_mv:8.2f} mV\n"
                    f"Peak-to-Peak       : {result['p2p']:8.2f} ADC\n"
                    f"                   {p2p_mv:8.2f} mV\n"
                    f"RMS Amplitude      : {result['rms']:8.2f} ADC\n"
                    f"                   {rms_mv:8.2f} mV\n"
                    f"Crest Factor       : {result['crest']:8.2f}\n"
                    f"Maximum ADC        : {result['max_adc']:8d}\n"
                    f"Minimum ADC        : {result['min_adc']:8d}\n"
                    f"Mean ADC           : {result['mean']:8.2f}\n"
                    f"Standard Deviation : {result['std']:8.2f}"
                )

                # -------------------------------------
                # FREQUENCY-DOMAIN PARAMETERS
                # -------------------------------------

                frequency_text.set_text(
                    f"Dominant Frequency : {result['dominant']:8.2f} Hz\n"
                    f"Minimum Significant: {result['min_freq']:8.2f} Hz\n"
                    f"Maximum Significant: {result['max_freq']:8.2f} Hz\n"
                    f"Amplitude Threshold: {FREQUENCY_THRESHOLD*100:7.1f} %\n"
                    f"FFT Resolution     : {frequency_resolution:8.2f} Hz\n"
                    f"Frequency Range    : 0 - {SAMPLE_RATE/2:.0f} Hz"
                )

                # -------------------------------------
                # ACQUISITION INFORMATION
                # -------------------------------------

                if result["rail_count"] > 0:

                    rail_status = (
                        f"ADC RAIL WARNING: {result['rail_count']} samples"
                    )

                else:

                    rail_status = (
                        "ADC RAILS: No samples at limits"
                    )

                acquisition_text.set_text(
                    f"Samples Received : {sample_count}\n"
                    f"Nominal Sample Rate: {SAMPLE_RATE} Hz\n"
                    f"FFT Samples      : {FFT_SIZE}\n"
                    f"Waveform Samples : {len(waveform_data)}\n"
                    f"ADC Reference    : {VREF:.2f} V\n"
                    f"ADC Resolution   : 12-bit\n\n"
                    f"{rail_status}"
                )

                # -------------------------------------
                # STATUS
                # -------------------------------------

                if result["rail_count"] > 0:

                    status_text.set_text(
                        "STATUS: CHECK ADC SIGNAL RANGE"
                    )

                    status_text.set_color("#b35a00")

                else:

                    status_text.set_text(
                        "STATUS: LIVE MONITORING"
                    )

                    status_text.set_color("black")

                sample_status.set_text(
                    f"Samples Received: {sample_count}"
                )

            fig.canvas.draw_idle()
            fig.canvas.flush_events()

            last_update = now

        plt.pause(0.001)

# =====================================================
# 14. ERROR HANDLING
# =====================================================

except KeyboardInterrupt:

    print("\nStopping vibration analysis...")

except serial.SerialException as error:

    print("\nSerial connection error:", error)

except Exception as error:

    print("\nUnexpected error:", error)

finally:

    if ser is not None and ser.is_open:
        ser.close()

    plt.ioff()
    plt.close("all")

    print("\nSerial connection closed.")
    print("Vibration analysis completed.")
