# Reinforced Concrete Beam Design Tool

An offline, lightweight desktop application for designing rectangular reinforced concrete beams in accordance with **ACI 318-19** and **CSA A23.3-19** building codes. Built with Python and Tkinter — no third-party GUI framework required.

![Application Screenshot](screenshot.png)
*Screenshot placeholder — replace with an actual screenshot of the application window.*

---

## Features

- **Dual code support** — select ACI 318-19 (US) or CSA A23.3-19 (Canada) via radio buttons
- **Three beam types** — Simply Supported, Cantilever, Continuous
- **Complete design workflow** — inputs for geometry, materials, loads, and cover
- **Step-by-step calculation panel** — every intermediate value shown with the exact code clause reference (e.g. *ACI 318-19 Section 9.6.1.2*, *CSA A23.3-19 Clause 10.5.1.2*)
- **Built-in rebar tables** — #3 through #11 (ACI) and 10M through 35M (CSA)
- **Smart rebar selection** — recommends practical bar arrangements ranked by efficiency
- **PDF report export** — generates a professional engineering report with all inputs, calculations, clause references, and results
- **Offline & portable** — pure Python standard library + `fpdf2` only; no internet required
- **Cross-platform** — runs on Windows, macOS, and Linux

---

## Installation

### Prerequisites

- Python 3.7 or later

### Steps

```bash
# Clone the repository
git clone https://github.com/your-username/beam-design.git
cd beam-design

# Install dependencies
pip install -r requirements.txt
```

### Run the application

```bash
python main.py
```

---

## Usage

1. Select the design code (**ACI 318-19** or **CSA A23.3-19**)
2. Choose the beam type (**Simply Supported**, **Cantilever**, or **Continuous**)
3. Enter the input parameters:
   - `b` — beam width (mm)
   - `h` — beam total depth (mm)
   - `L` — span length (m)
   - `f'c` — concrete compressive strength (MPa)
   - `fy` — steel yield strength (MPa)
   - `Dead Load` — service dead load including self-weight (kN/m)
   - `Live Load` — service live load (kN/m)
   - `Cover` — clear cover to stirrup (mm)
4. Click **Calculate**
5. Review the **Summary** tab for final results and the **Step-by-Step** tab for detailed calculations
6. Click **Export PDF Report** to save a complete engineering report

---

## Project Structure

```
beam-design/
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
├── LICENSE                  # MIT License
├── CONTRIBUTING.md          # Contribution guide
├── calculations/
│   ├── aci.py               # ACI 318-19 design calculations
│   └── csa.py               # CSA A23.3-19 design calculations
├── gui/
│   └── interface.py         # Tkinter user interface
└── utils/
    ├── rebar_table.py       # Rebar dimension tables and selection
    └── report_pdf.py        # PDF report generator
```

---

## Code References

### ACI 318-19

| Section | Description |
|---------|-------------|
| 5.3.1   | Factored load combinations |
| 8.3.3   | Approximate moments for beams |
| 9.3.1.1 | Effective depth requirements |
| 9.6.1.2 | Minimum flexural reinforcement |
| 21.2.2  | Strength reduction factor (φ = 0.9) |
| 22.2.2.4.3 | Stress-block factor β₁ |
| 22.3.1.1 | Nominal moment strength |
| Table 18.2.1 | Tension-controlled strain limit (εt ≥ 0.005) |

### CSA A23.3-19

| Clause | Description |
|--------|-------------|
| 8.3.2  | Factored load combinations |
| 9.2.3  | Approximate moments for beams |
| 9.3.1  | Effective depth requirements |
| 10.1.3 | Factored moment resistance |
| 10.1.7 | Stress-block factors α₁, β₁ |
| 10.5.1.2 | Minimum flexural reinforcement |
| 10.5.2 | Maximum reinforcement (tension-controlled) |
| 8.4.2  | Material resistance factor for concrete (φc = 0.65) |
| 8.4.3  | Material resistance factor for steel (φs = 0.85) |

---

## License

Distributed under the **MIT License**. See `LICENSE` for more information.

---

## Contributing

Contributions are welcome! Please see `CONTRIBUTING.md` for guidelines.
