# Schematics and waveforms

Files ending in `-schematic.png` are the original OrCAD Capture schematics, extracted at the original resolution from the supplied project documents. Images ending in `-pspice.png` are original PSpice Probe captures. The settings images record the archived PSpice configuration.

Images ending in `-ngspice.png` are generated from the fresh runs using [simulate.py](../simulate.py). Each shows load voltage and current over the final cycle and the switching-node and PWM detail over a 2 ms interval. [The comparison](full-bridge-comparison.png) overlays the three full-bridge outputs at the nominal load.
