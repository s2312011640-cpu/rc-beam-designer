"""
Main GUI for the Reinforced Concrete Beam Design application.

Provides a Tkinter interface with input fields, design code
selection, beam type selection, results display, and a detailed
step-by-step calculation panel referencing each code clause.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from calculations.aci import design_beam as design_aci
from calculations.csa import design_beam as design_csa
from utils.rebar_table import format_rebar_option


class BeamDesignApp:
    """Tkinter application for reinforced concrete beam design."""

    def __init__(self, root):
        self.root = root
        self.root.title("Reinforced Concrete Beam Design — ACI 318-19 / CSA A23.3-19")
        self.root.minsize(1100, 700)

        # ---- Variables ----
        self.code_var = tk.StringVar(value="ACI")
        self.beam_type_var = tk.StringVar(value="simply_supported")

        self.b_var = tk.DoubleVar(value=300)
        self.h_var = tk.DoubleVar(value=500)
        self.L_var = tk.DoubleVar(value=6.0)
        self.fc_var = tk.DoubleVar(value=30)
        self.fy_var = tk.DoubleVar(value=420)
        self.dead_var = tk.DoubleVar(value=25)
        self.live_var = tk.DoubleVar(value=15)
        self.cover_var = tk.DoubleVar(value=40)

        # ---- Cached state for PDF export ----
        self._last_result = None
        self._last_inputs = None

        # ---- Build the UI ----
        self._build_ui()

    # -----------------------------------------------------------------
    # Layout
    # -----------------------------------------------------------------
    def _build_ui(self):
        # Main paned window splits inputs (left) and results (right)
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        left_frame = ttk.Frame(paned, padding=10)
        right_frame = ttk.Frame(paned, padding=10)
        paned.add(left_frame, weight=1)
        paned.add(right_frame, weight=2)

        self._build_inputs(left_frame)
        self._build_outputs(right_frame)

    # -----------------------------------------------------------------
    # Left panel — Inputs
    # -----------------------------------------------------------------
    def _build_inputs(self, parent):
        # --- Title ---
        lbl_title = ttk.Label(parent, text="Beam Design Inputs",
                              font=("Segoe UI", 13, "bold"))
        lbl_title.grid(row=0, column=0, columnspan=2, pady=(0, 12), sticky="w")

        # --- Code selection ---
        row = 1
        ttk.Label(parent, text="Design Code:").grid(
            row=row, column=0, sticky="w", pady=2)
        code_frame = ttk.Frame(parent)
        code_frame.grid(row=row, column=1, sticky="w", pady=2)
        ttk.Radiobutton(code_frame, text="ACI 318-19",
                        variable=self.code_var, value="ACI",
                        command=self._on_calc).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(code_frame, text="CSA A23.3-19",
                        variable=self.code_var, value="CSA",
                        command=self._on_calc).pack(side=tk.LEFT)

        # --- Beam type ---
        row += 1
        ttk.Label(parent, text="Beam Type:").grid(
            row=row, column=0, sticky="w", pady=2)
        type_combo = ttk.Combobox(parent, textvariable=self.beam_type_var,
                                  state="readonly", width=18)
        type_combo["values"] = ("simply_supported", "cantilever", "continuous")
        type_combo.grid(row=row, column=1, sticky="ew", pady=2)
        type_combo.bind("<<ComboboxSelected>>", lambda e: self._on_calc())

        # --- Section geometry ---
        row += 1
        ttk.Separator(parent, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)

        inputs = [
            ("b (mm):", self.b_var),
            ("h (mm):", self.h_var),
            ("L (m):", self.L_var),
            ("f'c (MPa):", self.fc_var),
            ("fy (MPa):", self.fy_var),
            ("Dead Load (kN/m):", self.dead_var),
            ("Live Load (kN/m):", self.live_var),
            ("Cover (mm):", self.cover_var),
        ]

        for i, (label, var) in enumerate(inputs, start=row + 1):
            ttk.Label(parent, text=label).grid(
                row=i, column=0, sticky="w", pady=2)
            entry = ttk.Entry(parent, textvariable=var, width=12)
            entry.grid(row=i, column=1, sticky="ew", pady=2)
            entry.bind("<KeyRelease>", lambda e, v=var: self._on_calc())

        # --- Calculate button ---
        row = row + len(inputs) + 1
        ttk.Separator(parent, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        row += 1
        btn = ttk.Button(parent, text="Calculate", command=self._on_calc)
        btn.grid(row=row, column=0, columnspan=2, pady=(6, 0))

        # --- Export PDF button ---
        row += 1
        self._export_btn = ttk.Button(
            parent, text="Export PDF Report", command=self._export_pdf)
        self._export_btn.grid(row=row, column=0, columnspan=2, pady=(6, 0))
        self._export_btn.state(["disabled"])

    # -----------------------------------------------------------------
    # Right panel — Results
    # -----------------------------------------------------------------
    def _build_outputs(self, parent):
        # Use a Notebook (tabbed) for Results + Step-by-Step
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True)

        # --- Tab 1: Summary ---
        summary_frame = ttk.Frame(notebook, padding=10)
        notebook.add(summary_frame, text="  Summary  ")

        self._summary_labels = {}
        fields = [
            ("code", "Code:"),
            ("Mu", "Mu (kN\u00b7m):"),
            ("d", "d (mm):"),
            ("As_req", "As required (mm\u00b2):"),
            ("As_min", "As min (mm\u00b2):"),
            ("As_max", "As max (mm\u00b2):"),
            ("As_final", "As final (mm\u00b2):"),
            ("rho", "\u03c1 required:"),
            ("rho_min", "\u03c1 min:"),
            ("rho_max", "\u03c1 max:"),
            ("ductility", "Ductility:"),
            ("phi_Mn", "\u03c6Mn / Mr (kN\u00b7m):"),
            ("status", "Status:"),
        ]

        for i, (key, label_text) in enumerate(fields):
            ttk.Label(summary_frame, text=label_text,
                      font=("Segoe UI", 9, "bold")).grid(
                row=i, column=0, sticky="w", pady=1)
            lbl_val = ttk.Label(summary_frame, text="\u2014",
                                font=("Consolas", 9))
            lbl_val.grid(row=i, column=1, sticky="w", pady=1, padx=(10, 0))
            self._summary_labels[key] = lbl_val

        # Rebar selection area
        ttk.Separator(summary_frame, orient="horizontal").grid(
            row=len(fields), column=0, columnspan=2,
            sticky="ew", pady=8)
        ttk.Label(summary_frame, text="Recommended Rebar:",
                  font=("Segoe UI", 9, "bold")).grid(
            row=len(fields) + 1, column=0, sticky="nw", pady=(0, 4))
        self._rebar_text = tk.Text(summary_frame, height=6, width=40,
                                   font=("Consolas", 9), wrap=tk.NONE,
                                   state=tk.DISABLED, bg="#f5f5f5",
                                   relief=tk.FLAT, bd=2)
        self._rebar_text.grid(row=len(fields) + 2, column=0,
                              columnspan=2, sticky="nsew", pady=(0, 4))
        summary_frame.grid_rowconfigure(len(fields) + 2, weight=1)
        summary_frame.grid_columnconfigure(1, weight=1)

        # --- Tab 2: Step-by-step ---
        steps_frame = ttk.Frame(notebook, padding=10)
        notebook.add(steps_frame, text="  Step-by-Step  ")

        self._steps_text = tk.Text(steps_frame, wrap=tk.WORD,
                                   font=("Consolas", 9),
                                   state=tk.DISABLED,
                                   bg="#fafafa", relief=tk.SUNKEN, bd=2)
        scroll_steps = ttk.Scrollbar(steps_frame, orient=tk.VERTICAL,
                                     command=self._steps_text.yview)
        self._steps_text.configure(yscrollcommand=scroll_steps.set)
        scroll_steps.pack(side=tk.RIGHT, fill=tk.Y)
        self._steps_text.pack(fill=tk.BOTH, expand=True)

    # -----------------------------------------------------------------
    # Calculation trigger
    # -----------------------------------------------------------------
    def _on_calc(self, *_):
        """Read inputs, run the appropriate design function, update outputs."""
        try:
            b = self.b_var.get()
            h = self.h_var.get()
            L = self.L_var.get()
            fc = self.fc_var.get()
            fy = self.fy_var.get()
            dead = self.dead_var.get()
            live = self.live_var.get()
            cover = self.cover_var.get()
        except (tk.TclError, ValueError):
            self._set_summary_error("Invalid numeric input.")
            return

        if any(v <= 0 for v in (b, h, L, fc, fy, dead, live, cover)):
            self._set_summary_error("All values must be positive.")
            return

        code = self.code_var.get()
        btype = self.beam_type_var.get()

        design_fn = design_aci if code == "ACI" else design_csa
        result = design_fn(b, h, L, fc, fy, dead, live, cover, btype)

        # Store for PDF export
        self._last_result = result
        self._last_inputs = {
            "code": code,
            "beam_type": btype,
            "b": b,
            "h": h,
            "L": L,
            "fc": fc,
            "fy": fy,
            "dead_load": dead,
            "live_load": live,
            "cover": cover,
        }
        self._export_btn.state(["!disabled"])

        self._update_summary(result)
        self._update_steps(result)

    # -----------------------------------------------------------------
    # Summary display
    # -----------------------------------------------------------------
    def _set_summary_error(self, msg):
        for key in self._summary_labels:
            self._summary_labels[key].configure(text="\u2014")
        self._summary_labels["status"].configure(text=msg, foreground="red")

    def _update_summary(self, result):
        labels = self._summary_labels
        labels["code"].configure(text=result["code"], foreground="#1a6fb5")
        labels["Mu"].configure(text=f"{result['Mu_kNm']:.3f}")
        labels["d"].configure(text=f"{result['d_mm']:.1f}")
        labels["As_req"].configure(text=f"{result['As_req_mm2']:.1f}")
        labels["As_min"].configure(text=f"{result['As_min_mm2']:.1f}")
        labels["As_max"].configure(text=f"{result['As_max_mm2']:.1f}")
        labels["As_final"].configure(text=f"{result['As_final_mm2']:.1f}")
        labels["rho"].configure(text=f"{result['rho']:.6f}")
        labels["rho_min"].configure(text=f"{result['rho_min']:.6f}")
        labels["rho_max"].configure(text=f"{result['rho_max']:.6f}")
        labels["ductility"].configure(text=result["ductility"])
        labels["phi_Mn"].configure(text=f"{result['phi_Mn_kNm']:.3f}")

        status = result.get("status", "OK")
        fg = "green" if status == "OK" else "#cc5500" if "CHECK" in status else "red"
        labels["status"].configure(text=status, foreground=fg)

        # Rebar options
        opts = result.get("rebar_options", [])
        self._rebar_text.configure(state=tk.NORMAL)
        self._rebar_text.delete("1.0", tk.END)
        if opts:
            for i, opt in enumerate(opts, 1):
                line = f"  {i}. {format_rebar_option(opt)}\n"
                self._rebar_text.insert(tk.END, line)
        else:
            self._rebar_text.insert(tk.END, "  (no rebar options computed)\n")
        self._rebar_text.configure(state=tk.DISABLED)

    # -----------------------------------------------------------------
    # Step-by-step display
    # -----------------------------------------------------------------
    def _update_steps(self, result):
        self._steps_text.configure(state=tk.NORMAL)
        self._steps_text.delete("1.0", tk.END)

        steps = result.get("steps", [])
        for step in steps:
            # Heading
            self._steps_text.insert(tk.END,
                f"{'='*60}\n")
            self._steps_text.insert(tk.END,
                f"STEP {step['step']}: {step['title']}\n",
                "heading")
            self._steps_text.insert(tk.END,
                f"{'='*60}\n")

            # Formula
            self._steps_text.insert(tk.END,
                f"Formula:  {step['formula']}\n", "formula")

            # Calculation
            self._steps_text.insert(tk.END,
                f"{step['calc']}\n")

            # Code clause
            self._steps_text.insert(tk.END,
                f"Reference: {step['clause']}\n\n", "clause")

        # Tag styling
        self._steps_text.tag_configure("heading",
                                       font=("Segoe UI", 10, "bold"),
                                       foreground="#1a6fb5")
        self._steps_text.tag_configure("formula",
                                       font=("Consolas", 9, "italic"),
                                       foreground="#555555")
        self._steps_text.tag_configure("clause",
                                       font=("Segoe UI", 9),
                                       foreground="#cc5500")

        if not steps:
            self._steps_text.insert(tk.END,
                "No step-by-step data available.\n")

        self._steps_text.configure(state=tk.DISABLED)

    # -----------------------------------------------------------------
    # PDF Export
    # -----------------------------------------------------------------
    def _export_pdf(self):
        """Open a Save dialog and export the PDF report."""
        if self._last_result is None or self._last_inputs is None:
            messagebox.showwarning("No Data", "Run a calculation first.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Save PDF Report",
        )
        if not filepath:
            return  # user cancelled

        try:
            from utils.report_pdf import export_pdf
            export_pdf(filepath, self._last_inputs, self._last_result)
            messagebox.showinfo(
                "Export Complete",
                f"PDF report saved successfully:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Export Error",
                                 f"Failed to export PDF:\n{e}")
