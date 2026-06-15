#!/usr/bin/env python3
"""
Reinforced Concrete Beam Design Tool.

Supports ACI 318-19 and CSA A23.3-19 design codes.
Run this script to launch the Tkinter GUI.

Usage
-----
    python main.py

Requirements
------------
Python 3.7+ (standard library only — no third-party packages required).
"""

import sys
import os

# Ensure the project root is on the module search path
_proj_root = os.path.dirname(os.path.abspath(__file__))
if _proj_root not in sys.path:
    sys.path.insert(0, _proj_root)

from gui.interface import BeamDesignApp
import tkinter as tk


def main():
    """Launch the reinforced concrete beam design application."""
    root = tk.Tk()
    BeamDesignApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
