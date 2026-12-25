"""QRNG + Statistical Audit project implementation.

Project 11: True Quantum Random Number Generator (QRNG) & Statistical Tester
1M1B Quantum Computing Virtual Internship

Important scope note:
- StatevectorSampler produces samples from an ideal mathematical simulation.
- AerSimulator with a noise model is a noisy simulation.
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
from scipy.stats import chisquare, norm


def validate_bits(bits: str, *, min_length: int = 1) -> str:
    """Validate and return a binary string."""
    if not isinstance(bits, str):
        raise TypeError("bits must be a string containing only '0' and '1'.")
    if len(bits) < min_length:
        raise ValueError(f"At least {min_length} bit(s) are required.")
    if any(bit not in "01" for bit in bits):
        raise ValueError("bits must contain only '0' and '1'.")
    return bits


def build_qrng_circuit(num_qubits: int = 8):
    """Build an n-qubit parallel Hadamard circuit with terminal measurements."""
    if not isinstance(num_qubits, int) or isinstance(num_qubits, bool) or num_qubits < 1:
        raise ValueError("num_qubits must be a positive integer.")
    try:
        from qiskit import QuantumCircuit
    except ImportError as exc:  # pragma: no cover - requires Colab dependencies
        raise ImportError(
            "Qiskit is not installed. Run the notebook's dependency-install cell first."
        ) from exc

    circuit = QuantumCircuit(num_qubits, num_qubits)
    circuit.h(range(num_qubits))
    circuit.barrier()
    circuit.measure(range(num_qubits), range(num_qubits))
    return circuit


def run_ideal_sampler(circuit, shots: int = 8192, seed: int | None = None):
    """Run the circuit with Qiskit's ideal StatevectorSampler and preserve shot order."""
    if shots < 1:
        raise ValueError("shots must be a positive integer.")
    try:
        from qiskit.primitives import StatevectorSampler
    except ImportError as exc:  # pragma: no cover - requires Colab dependencies
        raise ImportError("StatevectorSampler is unavailable; install Qiskit SDK 2.x.") from exc

    sampler = StatevectorSampler(default_shots=shots, seed=seed)
    pub_result = sampler.run([circuit], shots=shots).result()[0]
    if len(circuit.cregs) != 1:
        raise ValueError("The QRNG circuit is expected to use exactly one classical register.")
    register_name = circuit.cregs[0].name
    bit_array = getattr(pub_result.data, register_name)
    shot_strings = bit_array.get_bitstrings()
    cleaned = [item.replace(" ", "") for item in shot_strings]
    raw_bits = "".join(cleaned)
    validate_bits(raw_bits)
    return raw_bits, cleaned


def build_noise_model(
    p_one_read_as_zero: float = 0.10,
    t1_seconds: float = 50e-6,
    t2_seconds: float = 70e-6,
    h_gate_seconds: float = 50e-9,
):
    """Create a simple Aer noise model with T1/T2 relaxation and asymmetric readout.

    ReadoutError row 0 models a true |0> read; row 1 models a true |1> read.
    The [1, 0] entry in the second row is P(report 0 | true 1).
    """
    if not 0.0 <= p_one_read_as_zero < 1.0:
        raise ValueError("p_one_read_as_zero must be in [0, 1).")
    if min(t1_seconds, t2_seconds, h_gate_seconds) <= 0:
        raise ValueError("T1, T2, and gate duration must be positive.")
    if t2_seconds > 2 * t1_seconds:
        raise ValueError("Physical relaxation parameters require T2 <= 2*T1.")
    try:
        from qiskit_aer.noise import (
            NoiseModel,
            ReadoutError,
            thermal_relaxation_error,
        )
    except ImportError as exc:  # pragma: no cover - requires Colab dependencies
        raise ImportError("Qiskit Aer is not installed. Run the notebook setup cell.") from exc

    noise_model = NoiseModel()
    readout_error = ReadoutError(
        [[1.0, 0.0], [p_one_read_as_zero, 1.0 - p_one_read_as_zero]]
    )
    noise_model.add_all_qubit_readout_error(readout_error)
    thermal_error = thermal_relaxation_error(t1_seconds, t2_seconds, h_gate_seconds)
    noise_model.add_all_qubit_quantum_error(thermal_error, ["h"])
    return noise_model


def run_noisy_aer(circuit, noise_model, shots: int = 8192):
    """Run a circuit on AerSimulator with per-shot memory enabled."""
    if shots < 1:
        raise ValueError("shots must be a positive integer.")
    try:
        from qiskit import transpile
        from qiskit_aer import AerSimulator
    except ImportError as exc:  # pragma: no cover - requires Colab dependencies
        raise ImportError("Qiskit Aer is unavailable. Run the notebook setup cell.") from exc

    backend = AerSimulator(noise_model=noise_model)
    compiled = transpile(circuit, backend)
    result = backend.run(compiled, shots=shots, memory=True).result()
    shot_strings = result.get_memory(0)
    cleaned = [item.replace(" ", "") for item in shot_strings]
    raw_bits = "".join(cleaned)
    validate_bits(raw_bits)
    return raw_bits, cleaned, backend


def shannon_entropy(bits: str) -> float:
    """Return binary Shannon entropy in bits per bit (range 0 to 1)."""
    bits = validate_bits(bits)
    p0 = bits.count("0") / len(bits)
    p1 = 1.0 - p0
    entropy = 0.0
    for probability in (p0, p1):
        if probability > 0:
            entropy -= probability * math.log2(probability)
    return float(entropy)


def runs_test(bits: str) -> dict[str, float | int | None]:
    """Two-sided Wald-Wolfowitz runs test using a normal approximation.

    The test is undefined for fewer than two bits or a stream containing only
    one symbol. A continuity correction is applied to the normal approximation.
    """
    bits = validate_bits(bits, min_length=2)
    n = len(bits)
    n0 = bits.count("0")
    n1 = n - n0
    observed_runs = 1 + sum(bits[i] != bits[i - 1] for i in range(1, n))

    if n0 == 0 or n1 == 0:
        return {
            "runs_observed": int(observed_runs),
            "runs_expected": None,
            "runs_z": None,
            "runs_p_value": None,
        }

    expected_runs = 1.0 + (2.0 * n0 * n1) / n
    variance = (
        2.0 * n0 * n1 * (2.0 * n0 * n1 - n)
        / (n * n * (n - 1))
    )
    if variance <= 0:
        return {
            "runs_observed": int(observed_runs),
            "runs_expected": float(expected_runs),
            "runs_z": None,
            "runs_p_value": None,
        }

    difference = observed_runs - expected_runs
    # Continuity correction moves the observed count 0.5 toward the mean.
    corrected_difference = math.copysign(max(abs(difference) - 0.5, 0.0), difference)
    z_score = corrected_difference / math.sqrt(variance)
    p_value = 2.0 * float(norm.sf(abs(z_score)))
    return {
        "runs_observed": int(observed_runs),
        "runs_expected": float(expected_runs),
        "runs_z": float(z_score),
        "runs_p_value": float(p_value),
    }


def statistical_audit(bits: str, alpha: float = 0.05) -> dict[str, Any]:
    """Evaluate balance, entropy, Pearson chi-square, and runs independence."""
    bits = validate_bits(bits, min_length=2)
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1.")
    n = len(bits)
    n0 = bits.count("0")
    n1 = n - n0
    chi = chisquare([n0, n1], f_exp=[n / 2.0, n / 2.0])
    runs = runs_test(bits)
    chi_pass = float(chi.pvalue) > alpha
    runs_p = runs["runs_p_value"]
    runs_pass = runs_p is not None and float(runs_p) > alpha
    return {
        "total_bits": n,
        "zeros": n0,
        "ones": n1,
        "zero_percent": 100.0 * n0 / n,
        "one_percent": 100.0 * n1 / n,
        "shannon_entropy": shannon_entropy(bits),
        "chi_square_statistic": float(chi.statistic),
        "chi_square_p_value": float(chi.pvalue),
        **runs,
        "chi_square_pass": bool(chi_pass),
        "runs_test_pass": bool(runs_pass),
        "audit_verdict": "PASS" if (chi_pass and runs_pass) else "REVIEW",
        "alpha": alpha,
        "interpretation": (
            "No statistically significant imbalance or runs-pattern departure was detected at this alpha."
            if chi_pass and runs_pass
            else "At least one test flagged a departure or could not be evaluated; inspect the metrics."
        ),
    }


def von_neumann_extract(bits: str) -> str:
    """Remove static single-bit bias using non-overlapping pairs: 01->0, 10->1."""
    bits = validate_bits(bits, min_length=2)
    output: list[str] = []
    for index in range(0, len(bits) - 1, 2):
        pair = bits[index:index + 2]
        if pair == "01":
            output.append("0")
        elif pair == "10":
            output.append("1")
        # 00 and 11 are discarded.
    return "".join(output)


def classical_prng_bits(length: int, seed: int = 2026) -> str:
    """Create a reproducible Python PRNG baseline; this is not a quantum source."""
    if length < 1:
        raise ValueError("length must be positive.")
    rng = random.Random(seed)
    return "".join(str(rng.getrandbits(1)) for _ in range(length))


def bounded_integer_from_bits(bits: str, low: int, high: int) -> int:
    """Map a bitstream uniformly to [low, high] using rejection sampling.

    This function consumes consecutive fixed-width candidates and rejects values
    outside the requested range. It never uses modulo reduction.
    """
    bits = validate_bits(bits)
    if not isinstance(low, int) or not isinstance(high, int) or low > high:
        raise ValueError("low and high must be integers with low <= high.")
    span = high - low + 1
    if span == 1:
        return low
    width = (span - 1).bit_length()
    for start in range(0, len(bits) - width + 1, width):
        candidate = int(bits[start:start + width], 2)
        if candidate < span:
            return low + candidate
    raise ValueError("The supplied bitstream did not contain an accepted candidate.")


def hex_token_from_bits(bits: str, n_bytes: int = 16) -> str:
    """Format the first n_bytes*8 bits as a hexadecimal demonstration token."""
    if n_bytes < 1:
        raise ValueError("n_bytes must be positive.")
    bits = validate_bits(bits, min_length=n_bytes * 8)
    return f"{int(bits[:n_bytes * 8], 2):0{n_bytes * 2}x}"


def audit_rows(named_streams: dict[str, str], alpha: float = 0.05) -> list[dict[str, Any]]:
    """Build tabular audit records for multiple named bitstreams."""
    rows = []
    for source, bits in named_streams.items():
        row = statistical_audit(bits, alpha=alpha)
        row["source"] = source
        rows.append(row)
    return rows


def save_audit_csv(rows: Sequence[dict[str, Any]], output_path: str | Path) -> Path:
    """Save audit rows as CSV and return the resulting path."""
    if not rows:
        raise ValueError("rows cannot be empty.")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return output_path
