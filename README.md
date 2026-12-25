# Quantum Random Number Generator (QRNG) & Statistical Tester

**1M1B Quantum Computing Virtual Internship · Intermediate Project 11:**
**True Quantum Random Number Generator (QRNG) & Statistical Tester****  
**Domain:** Quantum Information & Cryptography  
**Prepared by:** Zeeshan Ali Sheikh

This project implements a simulator-based QRNG workflow in Python and Qiskit. It builds Hadamard-based one- and eight-qubit circuits, retains shot-level measurement strings, compares the ideal simulator sample with a seeded classical PRNG, audits statistical properties, adds a controlled noise model, and applies Von Neumann extraction and rejection sampling.

> **Scope note:** the executed results in this repository are from `StatevectorSampler` and `AerSimulator`. Both are simulations.

## Project highlights

- One-qubit Hadamard coin-flip circuit and parallel eight-qubit measurement circuit.
- Qiskit `StatevectorSampler` ideal sampling with shot strings preserved in order.
- Python `random.Random` baseline generated with a fixed seed for repeatability.
- Shannon entropy, Pearson chi-square frequency test and Wald–Wolfowitz runs test.
- Qiskit Aer noise model with T1/T2 thermal relaxation and asymmetric readout error.
- Von Neumann pair extraction (`01 → 0`, `10 → 1`; discard `00` and `11`).
- Rejection sampling for bounded integers and hexadecimal bitstream formatting.
- CSV audit report and JSON execution metadata.

## Execution environment and configuration

The completed Google Colab run recorded:

| Setting | Value |
|---|---:|
| Qiskit SDK | 2.6.3 |
| Qiskit Aer | 0.18.4 |
| NumPy | 2.4.6 |
| Qubits | 8 |
| Shots per multi-qubit execution | 8,192 |
| Bits per ideal/noisy stream | 65,536 |
| Significance threshold | α = 0.05 |
| Physical QPU used | No |
| Run timestamp | 2026-12-25 04:24 IST (2026-12-24 22:54 UTC) |

The illustrative Aer noise profile used T1 = 50 μs, T2 = 70 μs, a 50 ns Hadamard-gate duration and a 10% probability of reporting a true `1` as `0`. These parameters are a controlled simulation profile, not calibration data from a real IBM device.

## Observed results

The table below is taken from the completed run's `qrng_audit_results.csv`. P-values are rounded for display; the noisy Aer chi-square p-value is shown in scientific notation.

| Bitstream | Bits | Zeros | Shannon entropy | χ² p-value | Runs p-value | Audit |
|---|---:|---:|---:|---:|---:|---|
| Classical PRNG | 65,536 | 50.496% | 0.999929 | 0.011115 | 0.572264 | REVIEW |
| Ideal StatevectorSampler | 65,536 | 49.442% | 0.999910 | 0.004245 | 0.763027 | REVIEW |
| Noisy AerSimulator | 65,536 | 55.077% | 0.992551 | 6.07 × 10⁻¹⁴⁹ | 0.263313 | REVIEW |
| Von Neumann output | 16,159 | 50.628% | 0.999886 | 0.110279 | 0.375851 | PASS |

**How to read this table:** at α = 0.05, the classical baseline and ideal-simulator sample were both flagged by the chi-square test, even though their entropy values were close to 1 and their runs tests were not flagged. The noisy Aer sample showed a pronounced frequency bias toward zero. The extracted sample passed both selected tests and retained 24.66% of the original noisy bits. These are results from one finite sample, not proof that any source is random or secure. The PRNG and ideal-simulator chi-square flags should be reported transparently and explored with additional independent seeds if the experiment is extended; they must not be silently replaced with expected values.

The separate one-qubit coin-flip check used 2,048 bits and returned 49.07% zeros, entropy 0.999752, χ² p = 0.401083 and runs p = 0.569803 (PASS at α = 0.05).

## Repository contents

```text
.
├── 1M1B_Quantum_Computing_QRNG_Project.ipynb
├── qrng_project.py
├── 1M1B_Quantum_QRNG_Project_Report.docx
├── 1M1B_Quantum_QRNG_Project_Presentation.pptx
├── requirements.txt
└── assets/
    ├── qrng_outputs/
    │   ├── qrng_audit_results.csv
    │   └── qrng_run_metadata.json
    └── visual output/
        ├── qrng_architecture.png
        ├── qrng_circuit_schematic.png
        ├── expected_balance.png
        └── von_neumann_flow.png
```

`qrng_project.py` contains reusable circuit, simulator, statistical-audit and post-processing functions. The notebook writes new run outputs to a `qrng_outputs/` directory in the active Colab runtime; the repository keeps a copy of the completed run under `assets/qrng_outputs/`.

## Run in Google Colab

1. Open this notebook in [Google Colab], or upload the `.ipynb` file to Colab.
2. Run the notebook from top to bottom. Its setup cell installs Qiskit SDK 2.x, Qiskit Aer, NumPy, SciPy, Matplotlib, Pandas and `pylatexenc` (used by Matplotlib circuit drawing).
3. Confirm that the one-qubit check, ideal sampler, noisy Aer run, statistical audit, extractor and utility examples execute.
4. Review the displayed output tables and charts. The final cell writes `qrng_audit_results.csv` and `qrng_run_metadata.json` into `qrng_outputs/`.
5. Download the two generated files if you want to preserve a separate copy of a new run. Do not overwrite the archived run files without keeping the original results for comparison.

For a local environment, install the packages listed in `requirements.txt` and run the notebook with Jupyter. Python 3.10 or later is recommended.

## Interpretation and limitations

- `StatevectorSampler` calculates the ideal circuit distribution with classical computation and samples from it; it is not a physical quantum random source.
- `AerSimulator` applies the specified noise model in simulation; it is not an IBM device and the noise settings are illustrative.
- Entropy, chi-square and runs tests assess selected statistical properties of a finite sample. Passing them does not certify true randomness, independence in every possible sense, or cryptographic security.
- A p-value below 0.05 is a sample-level flag under the stated null model. It does not by itself diagnose a circuit bug. The completed classical and ideal samples were both flagged by chi-square and are intentionally reported as `REVIEW`.
- The Von Neumann extractor assumes independent input bits with a stable bias. It discards many pairs and is not a universal extractor for correlated or time-varying sources.
- The hexadecimal output is a formatting demonstration only. Do not use simulator-derived output as a production cryptographic key.

## References, Credits and Acknowledgement

1. 1M1B, *Quantum Computing Internship Handbook*, Intermediate Project 11, pp. 22–29.
2. 1M1B, *Quantum Computing Virtual Internship – Project Submission Guidelines*, pp. 1–3.
3. IBM Quantum, [StatevectorSampler API](https://qiskit.qotlabs.org/docs/api/qiskit/qiskit.primitives.StatevectorSampler).
4. IBM Quantum, [Build noise models](https://quantum.cloud.ibm.com/docs/en/qiskit/build-noise-models).
5. SciPy, [`scipy.stats.chisquare`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chisquare.html).
6. Python Software Foundation, [`random` — Generate pseudo-random numbers](https://docs.python.org/3/library/random.html).
