"""Reproduce the inverter cases from the included OrCAD Capture netlists."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parent
MAINS_HZ = 50
CARRIER_HZ = 5_000
STOP_S = 0.080
MAX_STEP_S = 1e-6
WAVE_NAMES = (
    "time_s", "v_resistor_v", "v_load_node_v", "v_leg_a_v", "v_leg_b_v",
    "i_feed_a", "i_return_a", "i_series_load_a", "v_reference_v", "v_gate_v",
)
COMPARATOR = re.compile(
    r"^E(\S+)\s+(\S+)\s+(\S+)\s+VALUE\s*\{\s*IF\s*\("
    r"\s*(.*?)\s*(<=|>=|<|>)\s*(.*?)\s*,\s*(\d+)\s*,\s*(\d+)"
    r"\s*\)\s*\}\s*$", re.IGNORECASE | re.MULTILINE,
)
CARRIER = re.compile(
    r"^\+PULSE\s+([+-]?\d+)\s+([+-]?\d+)\s+0\s+100u\s+100u\s+"
    r"1[np]\s+200u[ \t]*$", re.IGNORECASE | re.MULTILINE,
)
DEVICE_MODELS = """
.model Sbreak SW (RON=1 ROFF=1MEG VT=0.5 VH=0)
.model Dbreak D (IS=1e-14 RS=0.1 CJO=100f)
"""
PROTOTYPE_MODEL = (
    ".model IRF840 NMOS (LEVEL=1 VTO=4 KP=1.5 RD=0.42 RS=0.42"
    " CGSO=5e-10 CGDO=2e-10 CBD=50p CBS=50p)"
)
FAILURE = re.compile(r"\berror\b|\babort(?:ed)?\b|timestep too small", re.IGNORECASE)


def build_deck(config: dict, resistance: float) -> str:
    """Translate the Capture syntax and retain the original circuit connections."""
    original = (ROOT / config["capture_netlist"]).read_text()
    prototype = config["prototype"]
    lines = original.splitlines()
    switches = sum(line.startswith("M_" if prototype else "X_S") for line in lines)
    diodes = sum(line.startswith("D_D") for line in lines)
    if (switches, diodes) != (config["switches"], config["diodes"]):
        raise ValueError(f"Unexpected device count in {config['capture_netlist']}")

    def comparator(match: re.Match) -> str:
        name, pos, neg, left, relation, right, yes, no = match.groups()
        if prototype:
            sign = 1 if relation.startswith(">") else -1
            expr = f"({yes}+{no})/2 + ({yes}-{no})/2*tanh({sign}*(({left})-({right}))/0.003)"
        else:
            expr = f"ternary_fcn(({left}) {relation} ({right}), {yes}, {no})"
        return f"B{name} {pos} {neg} V = {expr}"

    def triangle(match: re.Match) -> str:
        lo, hi = match.groups()
        frames = int(round(2 * CARRIER_HZ * STOP_S))
        half_period_us = 1e6 / (2 * CARRIER_HZ)
        points = [f"{i*half_period_us:g}u {hi if i % 2 else lo}" for i in range(frames + 1)]
        rows = [" ".join(points[i:i + 8]) for i in range(0, len(points), 8)]
        return "+PWL(" + "\n+ ".join(rows) + ")"

    body = COMPARATOR.sub(comparator, original)
    body = CARRIER.sub(triangle, body)
    if re.search(r"^E\S+.*\bVALUE\b|^\+PULSE", body, re.IGNORECASE | re.MULTILINE):
        raise ValueError(f"Unsupported source syntax in {config['capture_netlist']}")
    if not prototype:
        body, changes = re.subn(
            r"^(R_R1\s+\S+\s+\S+)\s+10[ \t]*$", rf"\g<1> {resistance:g}",
            body, flags=re.MULTILINE,
        )
        if changes != 1:
            raise ValueError("Expected one 10 ohm series load resistor")

    load_high, load_low = config["load_nodes"]
    gate_args = ",".join(config["gate_nodes"])
    load_port = f"{load_high},{load_low}" if load_low != "0" else load_high
    if prototype:
        leg_a, leg_b = "N00959", "N00634"
        measures = "let feed = -i(L_L2)\nlet return_i = 0*time\n"
    else:
        inductors = dict((parts[0], parts[1:3]) for line in lines
                         if line.startswith("L_") for parts in [line.split()])
        leg_a, _ = inductors["L_L1"]
        _, leg_b = inductors["L_L2"]
        direction = "-" if inductors["L_L3"][0] == "0" else ""
        measures = f"let feed = i(L_L1)\nlet return_i = i(L_L2)\nlet series_i = {direction}i(L_L3)\n"
    if prototype:
        measures += f"let series_i = v({load_port})/{resistance:g}\n"
    measures += f"let resistor_v = v({load_port})\n"

    return (
        body + "\n" + (PROTOTYPE_MODEL if prototype else DEVICE_MODELS)
        + "\n.options method=gear reltol=0.01 abstol=1u vntol=1m itl4=500\n"
        ".control\nset wr_singlescale\nset wr_vecnames\nset numdgt=16\n"
        f"tran {MAX_STEP_S:g} {STOP_S:g} 0 {MAX_STEP_S:g}{' uic' if prototype else ''}\n"
        + measures
        + f"wrdata trace.dat resistor_v v({load_high}) v({leg_a}) v({leg_b})"
        f" feed return_i series_i v({config['reference_node']}) v({gate_args})\n"
        "quit\n.endc\n.end\n"
    )


def measure(signal: np.ndarray, config: dict, resistance: float) -> tuple[dict, dict]:
    t, load_v, _, leg_a, leg_b, feed, returned, load_i, ref, gate = signal.T
    duration = 1 / MAINS_HZ
    start = STOP_S - duration
    uniform_t = np.linspace(start, STOP_S, 20_000, endpoint=False)
    uniform_v = np.interp(uniform_t, t, load_v)
    uniform_i = np.interp(uniform_t, t, load_i)
    harmonics = np.abs(np.fft.rfft(uniform_v)) * (2 / len(uniform_v))
    fundamental = harmonics[1]
    diagnostic_spectrum = harmonics[1:51]
    low, high = float(np.min(uniform_v)), float(np.max(uniform_v))
    ohm_error = float(np.max(np.abs(load_v - resistance * load_i)))
    kcl_error = float(np.max(np.abs(feed - returned - load_i)))
    gate_threshold = 5.0 if config["prototype"] else 2.5
    gate_toggles = int(np.count_nonzero(np.diff(gate[t >= start] >= gate_threshold)))
    ref_spectrum = np.abs(np.fft.rfft(np.interp(uniform_t, t, ref)))
    ref_bin = int(np.argmax(ref_spectrum[1:]) + 1)
    metrics = {
        "resistance_ohm": resistance,
        "samples": len(t),
        "end_ms": float(t[-1] * 1000),
        "load_v_min_v": low,
        "load_v_max_v": high,
        "load_v_rms_v": float(np.sqrt(np.mean(uniform_v**2))),
        "load_i_rms_a": float(np.sqrt(np.mean(uniform_i**2))),
        "resistor_power_w": float(np.mean(uniform_v**2) / resistance),
        "fundamental_peak_v": float(fundamental),
        "thd_h2_to_h50_percent": float(100 * np.linalg.norm(diagnostic_spectrum[1:]) / fundamental),
        "largest_spectral_line_hz": int(np.argmax(diagnostic_spectrum) + 1) * MAINS_HZ,
        "gate_transitions_last_cycle": gate_toggles,
        "ohm_law_max_error_v": ohm_error,
        "load_junction_kcl_max_error_a": None if config["prototype"] else kcl_error,
    }
    checks = {
        "finite_samples": bool(np.isfinite(signal).all()),
        "strictly_increasing_time": bool(np.all(np.diff(t) > 0)),
        "completed_transient": bool(np.isclose(t[-1], STOP_S, atol=1e-10, rtol=0)),
        "generator_reference_50_hz": ref_bin == 1,
        "bipolar_load_voltage": low < -1 and high > 1,
        "largest_low_frequency_line_50_hz": metrics["largest_spectral_line_hz"] == MAINS_HZ,
        "pwm_gate_transitions": gate_toggles >= 15,
        "switching_nodes_vary": bool(np.ptp(leg_a) > 1 and np.ptp(leg_b) > 1),
        "resistive_load_ohm_law": ohm_error < 0.005,
    }
    if not config["prototype"]:
        checks["load_node_current_balance"] = kcl_error < 0.0005
    return metrics, checks


def style_axis(ax, ylabel: str) -> None:
    ax.set_ylabel(ylabel, fontsize=9)
    ax.grid(color="#ccd7e4", linewidth=0.7, alpha=0.75)
    ax.spines[["top", "right"]].set_visible(False)


def plot_waveform(case: str, values: np.ndarray, config: dict, metrics: dict, dest: Path) -> None:
    t, load_v, _, leg_a, leg_b, _, _, load_i, ref, gate = values.T
    last = t >= STOP_S - 1 / MAINS_HZ
    zoom = (t >= 0.064) & (t <= 0.066)
    fig, axes = plt.subplots(2, 2, figsize=(11, 6), layout="constrained")
    fig.suptitle(f"{case.replace('-', ' ').title()}  |  ngspice", fontsize=17, weight="bold")
    axes[0, 0].plot(t[last] * 1e3, load_v[last], color="#164e83", linewidth=1)
    axes[0, 0].set_title(f"Load-resistor voltage  ·  {metrics['load_v_rms_v']:.2f} V RMS")
    style_axis(axes[0, 0], "Voltage (V)")
    axes[1, 0].plot(t[last] * 1e3, load_i[last], color="#a3431f", linewidth=1)
    axes[1, 0].set_title(f"Load current  ·  {metrics['load_i_rms_a']:.2f} A RMS")
    style_axis(axes[1, 0], "Current (A)")
    labels = ("Filter input", "Upper phase node") if config["prototype"] else ("Leg A", "Leg B")
    for trace, color, label in zip((leg_a, leg_b), ("#164e83", "#0f766e"), labels):
        axes[0, 1].plot(t[zoom] * 1e3, trace[zoom], label=label, color=color, linewidth=1)
    axes[0, 1].set_title("Switching-node detail")
    axes[0, 1].legend(frameon=False, loc="best", fontsize=8)
    style_axis(axes[0, 1], "Voltage (V)")
    for trace, color, label in ((gate, "#a3431f", "Gate"), (ref, "#52525b", "Reference")):
        axes[1, 1].plot(t[zoom] * 1e3, trace[zoom], label=label, color=color, linewidth=1)
    axes[1, 1].set_title("PWM gate and sinusoidal reference")
    axes[1, 1].legend(frameon=False, loc="best", fontsize=8)
    style_axis(axes[1, 1], "Voltage (V)")
    for ax in axes[1]:
        ax.set_xlabel("Time (ms)")
    fig.savefig(dest, dpi=155)
    plt.close(fig)


def run_case(engine: str, name: str, config: dict, resistance: float,
             output: Path) -> tuple[dict, dict, np.ndarray]:
    deck = build_deck(config, resistance)
    with tempfile.TemporaryDirectory(prefix="inverter-") as workdir:
        work = Path(workdir)
        (work / "case.cir").write_text(deck)
        (output / f"{name}.cir").write_text(deck)
        run = subprocess.run(
            [engine, "-n", "-b", "case.cir"], cwd=work, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120, check=False,
        )
        log = run.stdout
        (output / f"{name}.log").write_text(log)
        if run.returncode or FAILURE.search(log):
            raise RuntimeError(f"{name} failed. See {output / (name + '.log')}")
        values = np.loadtxt(work / "trace.dat", skiprows=1)

    metrics, checks = measure(values, config, resistance)
    if not all(checks.values()):
        failed = ", ".join(key for key, passed in checks.items() if not passed)
        raise ValueError(f"{name} failed verification: {failed}")
    with (output / f"{name}.csv.gz").open("wb") as file:
        with gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as zipped:
            np.savetxt(zipped, values, delimiter=",", header=",".join(WAVE_NAMES),
                       comments="", fmt="%.12e")
    return {"case": name, **metrics}, checks, values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice", help="Path to ngspice or its executable name")
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced" / "results")
    parser.add_argument("--images", type=Path, default=ROOT / "reproduced" / "images")
    args = parser.parse_args()
    engine = shutil.which(args.ngspice)
    if engine is None:
        parser.error(f"Cannot find {args.ngspice!r}. Install ngspice or pass --ngspice.")
    for directory in (args.output, args.images):
        directory.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "circuits" / "manifest.json").read_text())
    cases = [(name, config, 15.0 if config["prototype"] else 10.0)
             for name, config in manifest.items()]
    for resistance in (5.0, 15.0):
        name = "seven-level-48-switch"
        cases.append((f"{name}-{resistance:g}ohm", manifest[name], resistance))
    with ThreadPoolExecutor(max_workers=4) as executor:
        tasks = [executor.submit(run_case, engine, *case, args.output) for case in cases]
        results = [task.result() for task in tasks]

    rows = []
    check_report = {}
    for (name, config, _), (metrics, checks, values) in zip(cases, results):
        plot_waveform(name, values, config, metrics, args.images / f"{name}-ngspice.png")
        rows.append(metrics)
        check_report[name] = checks

    case_metrics = {row["case"]: row for row in rows}
    july = case_metrics["five-level-32-switch-july"]["load_v_rms_v"]
    october = case_metrics["five-level-32-switch-october"]["load_v_rms_v"]
    load_rms = [case_metrics[f"seven-level-48-switch{suffix}"]["load_i_rms_a"]
                for suffix in ("-5ohm", "", "-15ohm")]
    check_report["cross_case"] = {
        "five_level_archive_revisions_agree_within_0_1_percent": abs(july - october) <= july * 0.001,
        "seven_level_rms_current_decreases_as_load_resistance_rises": load_rms[0] > load_rms[1] > load_rms[2],
    }
    with (args.output / "summary.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.output / "verification.json").write_text(json.dumps(check_report, indent=2) + "\n")
    fig, ax = plt.subplots(figsize=(10.5, 4.7), layout="constrained")
    chosen = ("three-level-16-switch-october", "five-level-32-switch-october", "seven-level-48-switch")
    for key, color, label in zip(chosen, ("#164e83", "#a3431f", "#0f766e"), ("3-level", "5-level", "7-level")):
        index = [row["case"] for row in rows].index(key)
        time, voltage = results[index][2][:, :2].T
        use = time >= STOP_S - 1 / MAINS_HZ
        ax.plot(time[use] * 1e3, voltage[use], color=color, label=label, linewidth=1.2)
    ax.legend(frameon=False, ncol=3, loc="upper right")
    style_axis(ax, "Load-resistor voltage (V)")
    ax.set_xlabel("Time (ms)")
    ax.set_title("Full-bridge variants  |  Final 50 Hz cycle with 10 Ω load", loc="left", weight="bold")
    fig.savefig(args.images / "full-bridge-comparison.png", dpi=155)
    plt.close(fig)
    if not all(check_report["cross_case"].values()):
        raise RuntimeError("Cross-case regression failed. See verification.json.")
    checks_run = sum(len(checks) for checks in check_report.values())
    print(f"{len(cases)} transient simulations and {checks_run} checks passed.")


if __name__ == "__main__":
    main()
