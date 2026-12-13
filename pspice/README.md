# Original OrCAD and PSpice projects

The [inventory](inventory.json) lists the members of each Capture project snapshot and the original Probe data that belongs with it. Identical source bundles are listed as aliases. Each distinct supplied file is represented, including earlier Capture backups, alternate simulation profiles, old solver logs, and the original summary documents.

| Snapshot | Contents |
| --- | --- |
| [MOSFET prototype](mosfet-prototype.zip) | IRF840 device schematic, design backup, netlist, and Capture image |
| [July 3- and 7-level](july-3-and-7-level.zip) | 8-switch and 24-switch designs, profiles, logs, DOCX, and two accompanying Probe datasets |
| [July 3- and 5-level full bridge](july-3-and-5-level-full-bridge.zip) | 16-switch and 32-switch designs, profiles, logs, PDF, and three accompanying Probe datasets |
| [October 3- and 5-level full bridge](october-3-and-5-level-full-bridge.zip) | Later design revisions, alternate profiles, updated run logs, PDF, and four accompanying Probe datasets |
| [August 7-level full bridge](august-7-level-full-bridge.zip) | 48-switch design, profile, logs, DOCX, and its Probe dataset |
| [October 7-level project index](october-7-level-project-index.zip) | Alternate Capture project index for the 48-switch design, with the same Probe dataset |

The three ZIP files ending in `-export.zip` retain the independently supplied exports from the same project families. Their corresponding Probe datasets are associated with the complete snapshots in the inventory.

## Opening the projects

1. Run `python restore_pspice.py july-3-and-7-level` from the repository root. Restore another snapshot by substituting its inventory key.
2. On Windows, open the relevant `.opj` in OrCAD Capture. Open the `.dsn` directly if an archived project index refers to a machine-specific directory.
3. Select the corresponding PSpice simulation profile. If necessary, regenerate the netlist from Capture and reselect the standard PSpice model libraries in the profile.
4. Open the restored `.dat` in PSpice Probe to inspect the trace from the original run. The matching `.prb` and `.mrk` files retain display and marker metadata.

The archived OrCAD Capture design and profile files were inspected as supplied. The fresh simulations in this repository were executed with ngspice. Cadence's installed `nom.lib` and device libraries are required for native PSpice runs. The MOSFET prototype archive contains a Capture schematic and netlist without a saved PSpice simulation profile or Probe output.

Original Probe datasets use gzip only as a transport format. The restoration script verifies the decompressed byte count and SHA-256 from the inventory. These binary files can contain many more traces than the selected channels recorded in the new ngspice CSV files. The archive's old Capture project files use Windows case-insensitive paths, which can differ in capitalization from the stored filenames.
