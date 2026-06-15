"""
PDF Report Generator for Reinforced Concrete Beam Design.

Uses the fpdf2 library to produce a professional engineering report
including all inputs, step-by-step calculations with code clause
references, rebar recommendations, and final design summary.
"""

import os
from datetime import datetime
from fpdf import FPDF

from utils.rebar_table import format_rebar_option

# Unicode to ASCII replacement map for PDF compatibility
_UNICODE_REPLACE = {
    "\u2212": "-",    # minus sign
    "\u00d7": "x",    # multiplication
    "\u00b2": "^2",   # superscript 2
    "\u00b3": "^3",   # superscript 3
    "\u221a": "sqrt", # square root
    "\u2713": "OK",   # check mark
    "\u2717": "FAIL", # ballot x
    "\u2192": "->",   # right arrow
    "\u2265": ">=",   # greater than or equal
    "\u2264": "<=",   # less than or equal
    "\u03c6": "phi",  # phi
    "\u03c1": "rho",  # rho
    "\u03b1": "alpha",# alpha
    "\u03b2": "beta", # beta
    "\u03b5": "eps",  # epsilon
    "\u2014": "--",   # em dash
    "\u2013": "-",    # en dash
    "\u2018": "'",    # left single quote
    "\u2019": "'",    # right single quote
    "\u201c": '"',    # left double quote
    "\u201d": '"',    # right double quote
    "\u00b7": ".",    # middle dot
    "\u00b0": "deg",  # degree
    "\u00b1": "+/-",  # plus-minus
    "\u2248": "~=",   # approximately
    "\u00f7": "/",    # division
}

def _ascii(text):
    """
    Replace Unicode characters with ASCII-safe equivalents for PDF output.
    Also strips any remaining non-latin1 characters.
    """
    if not isinstance(text, str):
        text = str(text)
    for u, a in _UNICODE_REPLACE.items():
        text = text.replace(u, a)
    # Force-encode to latin-1, replacing any remaining outliers
    return text.encode("latin-1", errors="replace").decode("latin-1")


class BeamDesignReport(FPDF):
    """Custom PDF class for beam design engineering reports."""

    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)

    # -----------------------------------------------------------------
    # Header / Footer
    # -----------------------------------------------------------------
    def header(self):
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 6, _ascii("Reinforced Concrete Beam Design Report"), align="L")
        self.cell(0, 6, self.page_y(), align="R", new_x="LMARGIN", new_y="NEXT")
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, _ascii(f"Page {self.page_no()}/{{nb}}"), align="C")

    def page_y(self):
        return _ascii(f"Page {self.page_no()}")

    # -----------------------------------------------------------------
    # Convenience helpers
    # -----------------------------------------------------------------
    def section_title(self, title):
        """Draw a section heading with underline."""
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(25, 80, 150)
        self.cell(0, 8, _ascii(title), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(25, 80, 150)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def subsection(self, title):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(60, 60, 60)
        self.cell(0, 7, _ascii(title), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def body_text(self, txt):
        self.set_font("Courier", "", 9)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5, _ascii(txt))
        self.ln(1)

    def clause_text(self, clause):
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(180, 90, 0)
        self.cell(0, 5, _ascii(f"Reference: {clause}"), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def kv_row(self, key, value):
        """Key-value row for tables."""
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        w = self.get_string_width(_ascii(key)) + 4
        self.cell(w, 6, _ascii(key))
        self.set_font("Courier", "", 10)
        self.cell(0, 6, _ascii(value), new_x="LMARGIN", new_y="NEXT")

    # -----------------------------------------------------------------
    # Build the full report
    # -----------------------------------------------------------------
    def build_report(self, inputs, result):
        """
        Compose the complete PDF report.

        Parameters
        ----------
        inputs : dict
            Keys: code, beam_type, b, h, L, fc, fy, dead_load, live_load, cover
        result : dict
            Output from design_beam — contains steps, rebar_options, design values.
        """
        self.alias_nb_pages()
        self.add_page()

        # ------ TITLE BLOCK ------
        self.set_font("Helvetica", "B", 18)
        self.set_text_color(20, 60, 130)
        self.cell(0, 10, _ascii("Reinforced Concrete Beam Design"), align="C",
                  new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 12)
        self.set_text_color(80, 80, 80)
        self.cell(0, 7, _ascii(
            f"Design Code: {result.get('code', inputs['code'])}"),
                  align="C", new_x="LMARGIN", new_y="NEXT")
        self.cell(0, 7, _ascii(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"),
                  align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(6)

        # ------ 1. INPUT PARAMETERS ------
        self.section_title("1. Input Parameters")

        beam_type_label = {
            "simply_supported": "Simply Supported",
            "cantilever": "Cantilever",
            "continuous": "Continuous",
        }.get(inputs["beam_type"], inputs["beam_type"])

        params = [
            ("Beam Type:", beam_type_label),
            ("b (mm):", f"{inputs['b']:.0f}"),
            ("h (mm):", f"{inputs['h']:.0f}"),
            ("Span L (m):", f"{inputs['L']:.3f}"),
            ("f'c (MPa):", f"{inputs['fc']:.0f}"),
            ("fy (MPa):", f"{inputs['fy']:.0f}"),
            ("Dead Load (kN/m):", f"{inputs['dead_load']:.2f}"),
            ("Live Load (kN/m):", f"{inputs['live_load']:.2f}"),
            ("Cover (mm):", f"{inputs['cover']:.0f}"),
        ]
        for k, v in params:
            self.kv_row(f"    {k}", v)
        self.ln(4)

        # ------ 2. STEP-BY-STEP CALCULATIONS ------
        self.section_title("2. Step-by-Step Calculations")

        steps = result.get("steps", [])
        for step in steps:
            # Step heading
            self.set_font("Helvetica", "B", 11)
            self.set_text_color(25, 80, 150)
            self.cell(0, 7,
                      _ascii(f"Step {step['step']}: {step['title']}"),
                      new_x="LMARGIN", new_y="NEXT")

            # Formula
            self.set_font("Courier", "I", 9)
            self.set_text_color(80, 80, 80)
            self.multi_cell(0, 5, _ascii(f"Formula:  {step['formula']}"))
            self.ln(1)

            # Calculation
            self.set_font("Courier", "", 9)
            self.set_text_color(30, 30, 30)
            self.multi_cell(0, 5, _ascii(step["calc"]))
            self.ln(1)

            # Clause
            self.clause_text(step["clause"])
            self.ln(2)

        # ------ 3. DESIGN SUMMARY ------
        self.add_page()
        self.section_title("3. Design Summary")

        code = result["code"]
        summary_items = [
            ("Maximum Factored Moment  Mu/Mf (kN-m):",
             f"{result['Mu_kNm']:.3f}"),
            ("Effective Depth  d (mm):", f"{result['d_mm']:.1f}"),
            ("Required Steel Area  As_req (mm^2):",
             f"{result['As_req_mm2']:.1f}"),
            ("Min Steel Area  As_min (mm^2):",
             f"{result['As_min_mm2']:.1f}"),
            ("Max Steel Area  As_max (mm^2):",
             f"{result['As_max_mm2']:.1f}"),
            ("Final Steel Area  As (mm^2):",
             f"{result['As_final_mm2']:.1f}"),
            (f"Reinforcement Ratio  rho:",
             f"{result['rho']:.6f}"),
            (f"Min rho:", f"{result['rho_min']:.6f}"),
            (f"Max rho:", f"{result['rho_max']:.6f}"),
            ("Neutral Axis Depth  a (mm):", f"{result['a_mm']:.1f}"),
            ("Neutral Axis Depth  c (mm):", f"{result['c_mm']:.1f}"),
            ("Steel Strain  et:", f"{result['epsilon_t']:.6f}"),
            ("Ductility:", result["ductility"]),
            (f"Design Capacity  phi_Mn/Mr (kN-m):",
             f"{result['phi_Mn_kNm']:.3f}"),
            ("Status:", result.get("status", "OK")),
        ]

        for k, v in summary_items:
            self.kv_row(f"    {k}", v)
        self.ln(4)

        # ------ 4. REBAR RECOMMENDATION ------
        self.section_title("4. Recommended Reinforcement")

        opts = result.get("rebar_options", [])
        if opts:
            self.body_text(_ascii(
                f"Required As = {result['As_final_mm2']:.1f} mm^2\n"
                "Recommended bar arrangements (in order of efficiency):\n"
            ))
            for i, opt in enumerate(opts, 1):
                self.body_text(
                    _ascii(f"  Option {i}:  {format_rebar_option(opt)}")
                )
            # Best option highlighted
            best = opts[0]
            self.ln(2)
            self.set_font("Helvetica", "B", 10)
            self.set_text_color(20, 120, 20)
            self.cell(0, 6,
                      _ascii(f"Recommended: {best['count']} - {best['bar_size']} "
                             f"(As = {best['total_area']:.0f} mm^2)"),
                      new_x="LMARGIN", new_y="NEXT")
        else:
            self.body_text(_ascii("(No rebar options available - section may need redesign.)"))

        self.ln(6)

        # ------ CLOSING ------
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(130, 130, 130)
        self.cell(0, 5,
                  _ascii(f"-- End of Report --  |  Generated by Beam Design Tool  |  "
                         f"{datetime.now().strftime('%Y-%m-%d %H:%M')}"),
                  align="C", new_x="LMARGIN", new_y="NEXT")


def export_pdf(filepath, inputs, result):
    """
    Build and save the PDF report to *filepath*.

    Parameters
    ----------
    filepath : str
        Full path for the output .pdf file.
    inputs : dict
        User inputs (code, beam_type, b, h, L, fc, fy, dead_load, live_load, cover).
    result : dict
        Design result from calculations.aci.design_beam or calculations.csa.design_beam.
    """
    pdf = BeamDesignReport()
    pdf.build_report(inputs, result)
    pdf.output(filepath)
