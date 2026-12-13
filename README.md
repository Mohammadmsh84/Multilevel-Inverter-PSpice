# Multilevel PWM Inverters

**Mohammad Mahdi Shamsaei**

OrCAD Capture designs and circuit simulations for 3-, 5-, and 7-level PWM inverters. The project includes the original PSpice project files and Probe data, the IRF840 MOSFET prototype, and a reproducible ngspice test suite.

[![Seven-level full-bridge OrCAD schematic](images/seven-level-48-switch-schematic.png)](images/seven-level-48-switch-schematic.png)

## Circuits and original results

| Design | Power switches | OrCAD circuit | Original PSpice result | Reproduced ngspice result |
| --- | ---: | --- | --- | --- |
| 3-level, early design | 8 | [Schematic](images/three-level-8-switch-schematic.png) | [Waveform](images/three-level-8-switch-pspice.png) | [Waveform](images/three-level-8-switch-ngspice.png) |
| 3-level full bridge | 16 | [Schematic](images/three-level-16-switch-schematic.png) | [Waveform](images/three-level-16-switch-pspice.png) | [July](images/three-level-16-switch-july-ngspice.png) · [October](images/three-level-16-switch-october-ngspice.png) |
| 5-level full bridge | 32 | [Schematic](images/five-level-32-switch-schematic.png) | [Waveform](images/five-level-32-switch-pspice.png) | [July](images/five-level-32-switch-july-ngspice.png) · [October](images/five-level-32-switch-october-ngspice.png) |
| 7-level, early design | 24 | [Schematic](images/seven-level-24-switch-schematic.png) | [Waveform](images/seven-level-24-switch-pspice.png) | [Waveform](images/seven-level-24-switch-ngspice.png) |
| 7-level full bridge | 48 | [Schematic](images/seven-level-48-switch-schematic.png) | [Waveform](images/seven-level-48-switch-pspice.png) | [5 Ω](images/seven-level-48-switch-5ohm-ngspice.png) · [10 Ω](images/seven-level-48-switch-ngspice.png) · [15 Ω](images/seven-level-48-switch-15ohm-ngspice.png) |
| IRF840 MOSFET prototype | 8 | [Schematic](images/prototype-schematic.png) | No saved Probe run was supplied | [Waveform](images/mosfet-prototype-ngspice.png) |

The visual labels refer to the topology. July and October designs use their own Capture netlists and may have different component values. The [archive map](pspice/README.md) lists all project revisions and includes the original [settings for the early designs](images/pspice-early-simulation-settings.png) and [full-bridge settings](images/pspice-full-bridge-settings.png).

## Circuit operation

Each level variant compares a 50 Hz sinusoidal reference against a stack of triangular carriers with 200 µs periods. Adjacent carrier bands have one volt of offset. The reference amplitude is 0.9 V for three levels, 1.9 V for five levels, and 2.9 V for seven levels. The Capture comparator outputs control the switch subcircuits. The full-bridge files also include a phase-inverted reference and additional gated devices. Diodes provide current paths when the controlled switches change state.

Two 2 mH branch inductors meet at the output node. The series load consists of a 10 Ω resistor and a 5 mH inductor. The netlists capture the original DC supply choices, including the 3-level full-bridge rail change from ±2,000 V in July to ±1,600 V in October, the 5-level full bridge's ±120 V rails, and ±95 V rails in both 7-level designs. They also retain the separate voltage sources within the switching networks. See the [case manifest](circuits/manifest.json) for the resistor-terminal, reference, and PWM measurement nodes.

The MOSFET prototype uses paired ±100 V supplies, eight IRF840 devices, four 20 µF capacitors initialized to 100 V, and 10 Ω gate resistors. The output filter comprises a 1 mH series inductor, a 10 µF shunt capacitor, and a 15 Ω load. Its 0.8 V reference and two carrier bands are defined in the [prototype netlist](circuits/mosfet-prototype.net).

## Reproduce the simulations

Install Python 3.11 or later and ngspice. The checked-in runs used ngspice 44.2.

```bash
git clone https://github.com/Mohammadmsh84/Multilevel-Inverter-PSpice.git
cd Multilevel-Inverter-PSpice
python -m pip install -r requirements.txt
python simulate.py
```

The script generates ten runnable decks, executes each for 80 ms with a 1 µs maximum time step, and writes logs, sampled waveforms, metrics, and figures to `reproduced/`. It exits with an error if ngspice aborts, a trace is incomplete, a case fails, or the cross-case checks fail. Use `--ngspice /path/to/ngspice` to select an executable. A single saved deck can also be run directly, for example:

```bash
ngspice -b results/seven-level-48-switch.cir
```

The standalone deck writes `trace.dat` in the current directory. The [results guide](results/README.md) describes the checked-in decks, logs, gzip CSV files, and their columns. To open a historical simulation in Cadence, follow the [PSpice restoration instructions](pspice/README.md).

### Portability choices

- Capture's `EVALUE IF` expressions use behavioral voltage sources in ngspice. All switch connections, reference amplitudes, supply voltages and diode polarities are taken from the archived netlists.
- The archived carrier profiles specify 100 µs rise, 100 µs fall, and a 1 ns or 1 ps top hold for a 200 µs period. PSpice logs flag the resulting period overrun. The reproduced runs use exact 5 kHz triangular piecewise-linear sources with zero top hold. They retain the archived amplitudes and offsets.
- The voltage-controlled switch uses 1 Ω on-resistance, 1 MΩ off-resistance, and a threshold halfway between the logged 0 V and 1 V switch transition endpoints. The diode uses the logged 10 fA saturation current, 0.1 Ω series resistance, and 100 fF zero-bias junction capacitance.
- The prototype uses an explicitly documented Level 1 NMOS approximation with a 4 V threshold and 0.84 Ω combined drain and source series resistance. A smooth 3 mV comparator transition and the archived capacitor initial conditions are used for that case. Its results describe this approximation of the supplied topology. The original Cadence IRF840 model was absent from the source archive.

## Verification results

Ten transients completed and **101 automated checks passed**. The checks cover finite and ordered samples, the 80 ms stop time, bipolar load voltage, 50 Hz reference and dominant low-frequency output, active PWM, resistor voltage/current consistency, and current balance at the junction of the two branch inductors. The repeated 5-level versions agree within the 0.1% RMS tolerance. The 48-switch load sweep verifies that the load current decreases as the load resistance increases.

[![Full-bridge load voltage over the last 50 Hz cycle](images/full-bridge-comparison.png)](images/full-bridge-comparison.png)

| Case | Load (Ω) | Resistor voltage RMS (V) | Load current RMS (A) | Voltage THD, H2–H50 |
| --- | ---: | ---: | ---: | ---: |
| 3-level, 8 switches | 10 | 61.44 | 6.14 | 0.48% |
| 3-level, 16 switches, July | 10 | 70.62 | 7.06 | 14.22% |
| 3-level, 16 switches, October | 10 | 61.58 | 6.16 | 14.95% |
| 5-level, 32 switches, July | 10 | 66.90 | 6.69 | 0.57% |
| 5-level, 32 switches, October | 10 | 66.90 | 6.69 | 0.57% |
| 7-level, 24 switches | 10 | 68.95 | 6.89 | 2.42% |
| 7-level, 48 switches | 5 | 55.94 | 11.19 | 2.04% |
| 7-level, 48 switches | 10 | 66.33 | 6.63 | 2.34% |
| 7-level, 48 switches | 15 | 69.30 | 4.62 | 1.82% |
| IRF840 MOSFET prototype | 15 | 73.24 | 4.88 | 42.72% |

Metrics use voltage measured **across the load resistor** and data interpolated onto a uniform 20,000-point grid over 60–80 ms. The THD column divides the root-sum-square amplitudes of harmonics 2 through 50 by the 50 Hz fundamental. It covers content through 2.5 kHz. The 5 kHz switching carrier and its sidebands are visible in the waveform detail and fall outside this metric. The designs use different rails, switching paths and models, so the table compares these particular simulations. The original PSpice captures retain their own probe definitions, solver settings, and run durations.

See the [full measurements](results/summary.csv), [assertion results](results/verification.json), [source netlists](circuits/), [waveform figures](images/), and [original file inventory](pspice/inventory.json).
