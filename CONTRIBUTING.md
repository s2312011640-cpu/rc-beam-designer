# Contributing to Reinforced Concrete Beam Design Tool

Thank you for considering contributing! This document outlines the simple guidelines to follow.

## How to Contribute

### Report a Bug

Open an [Issue](https://github.com/your-username/beam-design/issues) with:
- A clear description of the problem
- Steps to reproduce
- Expected vs actual behaviour
- Screenshots if applicable

### Suggest a Feature

Open an [Issue](https://github.com/your-username/beam-design/issues) with:
- A clear description of the proposed feature
- Why it would be useful
- Any relevant code references or standards

### Submit a Pull Request

1. Fork the repository
2. Create a new branch (`git checkout -b feature/your-feature`)
3. Make your changes
4. Run the application to verify everything works
5. Commit with a clear message (`git commit -m "Add feature: ..."`)
6. Push to your branch (`git push origin feature/your-feature`)
7. Open a Pull Request

## Code Style

- Follow PEP 8 conventions
- Keep functions focused and well-named
- Add docstrings explaining the purpose, parameters, and return values
- Reference applicable code clauses in comments (e.g. `# ACI 318-19 Section 9.6.1.2`)
- Test the application before submitting

## Adding a New Design Code

1. Create a new module `calculations/<code>.py` following the same pattern as `aci.py` / `csa.py`
2. Return a result dict with the same keys (see existing modules)
3. Each step must include: `step`, `title`, `formula`, `calc`, `clause`
4. Integrate the code in `gui/interface.py` and `utils/rebar_table.py`

## Questions?

Open an [Issue](https://github.com/your-username/beam-design/issues) for any questions.
