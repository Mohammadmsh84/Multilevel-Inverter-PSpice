# Reproducible simulation outputs

Each case has a standalone ngspice deck (`.cir`), its solver log (`.log`), and the native time samples for ten measured quantities (`.csv.gz`). The time column is in seconds, voltages in volts, and currents in amperes.

| Column | Meaning |
| --- | --- |
| `time_s` | Solver time |
| `v_resistor_v` | Differential voltage across the load resistor, positive from its output node to its return |
| `v_load_node_v` | Load output node relative to ground |
| `v_leg_a_v`, `v_leg_b_v` | Switching nodes at the two branch inductors. The prototype exports the filter input and upper phase node |
| `i_feed_a`, `i_return_a` | Inductor branch current into and out of the junction in the level variants. The prototype exports filter-inductor current with the return column set to zero |
| `i_series_load_a` | Current through the series load branch, with consistent resistor polarity |
| `v_reference_v`, `v_gate_v` | PWM reference and selected gate command or gate-to-source voltage |

[summary.csv](summary.csv) contains the measured values. [verification.json](verification.json) records the circuit and cross-case assertions. [Generated plots](../images) visualize the same traces. The [original PSpice Probe files](../pspice) record the historical runs.
