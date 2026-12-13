# Capture netlists

These text netlists are the electrical connectivity exported from the native OrCAD Capture projects. The [case manifest](manifest.json) maps each netlist to its source ZIP, measurement nodes, gate and reference signals, and expected device counts. Run the repository's [simulation driver](../simulate.py) to convert these exports into executable ngspice decks. The generated decks are also available under [results](../results).

The MOSFET prototype uses an IRF840 device reference. The level variants use the original breakout switch and diode references. See the [main README](../README.md) for the corresponding model parameters, portability changes, and per-circuit results.
