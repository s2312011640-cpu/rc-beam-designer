"""
CSA A23.3-19 reinforced concrete beam design calculations.

Each function references the applicable CSA A23.3-19 code clauses
so the user can cross-check every step of the design.
"""

from utils.rebar_table import CSA_REBAR, select_rebar


def design_beam(b, h, L, fc, fy, dead_load, live_load, cover,
                beam_type="simply_supported", bar_dia=20, stirrup_dia=10):
    """
    Design a rectangular beam per CSA A23.3-19.

    Parameters
    ----------
    b : float           Beam width (mm)
    h : float           Beam total depth (mm)
    L : float           Span length (m)
    fc : float          Concrete compressive strength (MPa)
    fy : float          Steel yield strength (MPa)
    dead_load : float   Service dead load (kN/m) – includes self-weight
    live_load : float   Service live load (kN/m)
    cover : float       Clear cover to stirrup (mm)
    beam_type : str     'simply_supported', 'cantilever', or 'continuous'
    bar_dia : float     Assumed longitudinal bar diameter (mm) for initial d
    stirrup_dia : float Assumed stirrup diameter (mm)

    Returns
    -------
    dict with design results including 'steps' (list of step dicts).
    """
    steps = []
    # Material resistance factors  (Clause 8.4.2, 8.4.3)
    phi_c = 0.65    # concrete
    phi_s = 0.85    # steel reinforcement
    # Flexure resistance factor — CSA uses phi_s for steel in flexure
    # The factored moment resistance Mr = phi_s * As * fy * (d - a/2)
    ec_ult = 0.0035  # ultimate concrete strain (Clause 10.1.7)

    # -----------------------------------------------------------------
    # STEP 1 — Factored load  (Clause 8.3.2)
    # -----------------------------------------------------------------
    wf = 1.2 * dead_load + 1.6 * live_load
    steps.append({
        "step": 1,
        "title": "Factored Load (wf)",
        "formula": "wf = 1.2 D + 1.6 L",
        "calc": f"wf = 1.2({dead_load}) + 1.6({live_load}) = {wf:.3f} kN/m",
        "clause": "CSA A23.3-19 Clause 8.3.2",
    })

    # -----------------------------------------------------------------
    # STEP 2 — Maximum factored moment  (Clause 9.2.3)
    # -----------------------------------------------------------------
    if beam_type == "simply_supported":
        Mf = wf * L ** 2 / 8
        form = "Mf = wf L\u00b2 / 8"
        clause = "CSA A23.3-19 Clause 9.2.3 (simply supported)"
    elif beam_type == "cantilever":
        Mf = wf * L ** 2 / 2
        form = "Mf = wf L\u00b2 / 2"
        clause = "CSA A23.3-19 Clause 9.2.3 (cantilever)"
    else:  # continuous
        Mf_neg = wf * L ** 2 / 10
        Mf_pos = wf * L ** 2 / 16
        Mf = max(Mf_neg, Mf_pos)
        form = "Mf = max(wf L\u00b2/10, wf L\u00b2/16)"
        clause = ("CSA A23.3-19 Clause 9.2.3 "
                  "(continuous \u2013 approximate moments)")

    Mf_Nmm = Mf * 1e6
    steps.append({
        "step": 2,
        "title": "Maximum Factored Moment (Mf)",
        "formula": form,
        "calc": f"Mf = {Mf:.3f} kN\u00b7m  =  {Mf_Nmm:.2e} N\u00b7mm",
        "clause": clause,
    })

    # -----------------------------------------------------------------
    # STEP 3 — Effective depth  (Clause 9.3.1)
    # -----------------------------------------------------------------
    d = h - cover - stirrup_dia - bar_dia / 2
    steps.append({
        "step": 3,
        "title": "Effective Depth (d)",
        "formula": "d = h \u2212 cover \u2212 stirrup_dia \u2212 bar_dia/2",
        "calc": (f"d = {h} \u2212 {cover} \u2212 {stirrup_dia} \u2212 {bar_dia}/2"
                f"  =  {d:.1f} mm"),
        "clause": "CSA A23.3-19 Clause 9.3.1",
    })

    # -----------------------------------------------------------------
    # STEP 4 — Stress-block factors α₁, β₁  (Clause 10.1.7)
    # -----------------------------------------------------------------
    alpha1 = max(0.85 - 0.0015 * fc, 0.67)
    beta1 = max(0.97 - 0.0025 * fc, 0.67)
    steps.append({
        "step": 4,
        "title": "Stress-Block Factors (\u03b1\u2081, \u03b2\u2081)",
        "formula": ("\u03b1\u2081 = 0.85 \u2212 0.0015 f'c  \u2265 0.67\n"
                    "\u03b2\u2081 = 0.97 \u2212 0.0025 f'c  \u2265 0.67"),
        "calc": (f"\u03b1\u2081 = max(0.85 \u2212 0.0015\u00d7{fc}, 0.67)"
                f"  =  {alpha1:.3f}\n"
                f"\u03b2\u2081 = max(0.97 \u2212 0.0025\u00d7{fc}, 0.67)"
                f"  =  {beta1:.3f}"),
        "clause": "CSA A23.3-19 Clause 10.1.7",
    })

    # -----------------------------------------------------------------
    # STEP 5 — Minimum reinforcement  (Clause 10.5.1.2)
    # -----------------------------------------------------------------
    rho_min_tens = 0.2 * fc ** 0.5 / fy
    rho_min_abs = 1.4 / fy
    rho_min = max(rho_min_tens, rho_min_abs)
    As_min = rho_min * b * d
    steps.append({
        "step": 5,
        "title": "Minimum Reinforcement (\u03c1_min)",
        "formula": "\u03c1_min = max(0.2\u221af'c / fy,  1.4 / fy)",
        "calc": (f"\u03c1_min_tens = 0.2\u221a{fc} / {fy}  =  {rho_min_tens:.6f}\n"
                 f"\u03c1_min_abs  = 1.4 / {fy}            =  {rho_min_abs:.6f}\n"
                 f"\u03c1_min      = {rho_min:.6f}\n"
                 f"As_min = {rho_min:.6f} \u00d7 {b} \u00d7 {d:.1f}"
                f"  =  {As_min:.1f} mm\u00b2"),
        "clause": "CSA A23.3-19 Clause 10.5.1.2",
    })

    # -----------------------------------------------------------------
    # STEP 6 — Maximum reinforcement  (Clause 10.5.2)
    #          Tension-controlled limit εt ≥ 0.005
    # -----------------------------------------------------------------
    # c_max / d = ec_ult / (ec_ult + 0.005)  → tension-controlled boundary
    c_max = ec_ult / (ec_ult + 0.005) * d
    a_max = beta1 * c_max
    # As_max from equilibrium:  phi_c * alpha1 * fc * b * a_max = phi_s * As * fy
    # Maximum steel for tension-controlled behaviour:
    As_max_stl = phi_c * alpha1 * fc * b * a_max / phi_s / fy  # per material factors
    # Simplified code-level maximum (ignoring phi factors in ratio):
    rho_max = alpha1 * fc * a_max / (fy * d)
    # Use phi-adjusted value for actual limit check
    As_max = As_max_stl
    rho_max_for_check = As_max / (b * d)

    steps.append({
        "step": 6,
        "title": "Maximum Reinforcement (\u03c1_max) for Tension-Controlled Section",
        "formula": ("c_max = \u03b5_cu / (\u03b5_cu + 0.005) \u00d7 d\n"
                    "a_max = \u03b2\u2081 c_max\n"
                    "\u03c1c\u00b7\u03b1\u2081\u00b7fc\u00b7b\u00b7a_max = \u03c6s\u00b7As\u00b7fy  (equilibrium)"),
        "calc": (f"c_max = {ec_ult}/({ec_ult}+0.005)\u00d7{d:.1f}"
                f"  =  {c_max:.1f} mm\n"
                f"a_max = {beta1:.3f}\u00d7{c_max:.1f}"
                f"  =  {a_max:.1f} mm\n"
                f"As_max = {phi_c}\u00d7{alpha1:.3f}\u00d7{fc}\u00d7{b}\u00d7{a_max:.1f}"
                f" / ({phi_s}\u00d7{fy})\n"
                f"       = {As_max:.1f} mm\u00b2"),
        "clause": "CSA A23.3-19 Clause 10.5.2",
    })

    # -----------------------------------------------------------------
    # STEP 7 — Required reinforcement
    #          Solve Mr = Mf for As where:
    #          Mr = φs·As·fy·(d − a/2)
    #          a  = φs·As·fy / (φc·α₁·fc·b)
    # -----------------------------------------------------------------
    # Quadratic:  A·As² + B·As + C = 0
    # A = (φs·fy)² / (2·φc·α₁·fc·b)
    # B = -φs·fy·d
    # C = Mf
    A_coeff = (phi_s * fy) ** 2 / (2 * phi_c * alpha1 * fc * b)
    B_coeff = -phi_s * fy * d
    C_coeff = Mf_Nmm

    discriminant = B_coeff ** 2 - 4 * A_coeff * C_coeff
    if discriminant < 0:
        return _early_return(
            steps, Mf_Nmm, b, d, h, fc, fy,
            "No real solution \u2014 section too small for applied moment."
        )

    As_req = (-B_coeff - discriminant ** 0.5) / (2 * A_coeff)
    rho_req = As_req / (b * d)

    steps.append({
        "step": 7,
        "title": "Required Reinforcement (As_req)",
        "formula": ("Mr = \u03c6s\u00b7As\u00b7fy\u00b7(d \u2212 a/2)\n"
                    "a  = \u03c6s\u00b7As\u00b7fy / (\u03c6c\u00b7\u03b1\u2081\u00b7fc\u00b7b)\n"
                    "Solve quadratic for As when Mr = Mf"),
        "calc": (f"Mr = Mf = {Mf_Nmm:.2e} N\u00b7mm\n"
                 f"As_req = {As_req:.1f} mm\u00b2\n"
                 f"\u03c1_req = {As_req:.1f} / ({b}\u00d7{d:.1f})"
                 f"  =  {rho_req:.6f}"),
        "clause": "CSA A23.3-19 Clauses 10.1.7, 8.4.2, 8.4.3",
    })

    # -----------------------------------------------------------------
    # STEP 8 — Apply limits
    # -----------------------------------------------------------------
    As_final = As_req
    limit_note = ""
    if As_req < As_min:
        As_final = As_min
        limit_note = (f"As_req < As_min \u2192 use As_min. "
                      f"As = {As_min:.1f} mm\u00b2")
    elif As_req > As_max:
        As_final = As_max
        limit_note = (f"As_req > As_max \u2192 over-reinforced. "
                      f"As limited to {As_max:.1f} mm\u00b2. "
                      "Increase section.")
    else:
        limit_note = (f"As_min \u2264 As_req \u2264 As_max  \u2713  "
                      f"As = {As_req:.1f} mm\u00b2")

    steps.append({
        "step": 8,
        "title": "Check Reinforcement Limits",
        "formula": "As_min \u2264 As \u2264 As_max",
        "calc": limit_note,
        "clause": "CSA A23.3-19 Clauses 10.5.1.2, 10.5.2",
    })

    # -----------------------------------------------------------------
    # STEP 9 — Neutral axis, steel strain, ductility
    # -----------------------------------------------------------------
    a = phi_s * As_final * fy / (phi_c * alpha1 * fc * b)
    c = a / beta1
    if c > 0:
        epsilon_t = ec_ult * (d - c) / c
    else:
        epsilon_t = 0.050

    if epsilon_t >= 0.005:
        ductility_str = "Tension-controlled (ductile) \u2713"
    elif epsilon_t >= 0.002:
        ductility_str = "Transition zone \u2014 check Clause 10.5.2"
    else:
        ductility_str = "Compression-controlled \u2014 brittle; redesign recommended"

    steps.append({
        "step": 9,
        "title": "Neutral Axis & Steel Strain",
        "formula": ("a = \u03c6s\u00b7As\u00b7fy / (\u03c6c\u00b7\u03b1\u2081\u00b7fc\u00b7b)\n"
                    "c = a / \u03b2\u2081\n"
                    "\u03b5t = 0.0035 \u00b7 (d \u2212 c) / c"),
        "calc": (f"a = {phi_s}\u00d7{As_final:.1f}\u00d7{fy} / "
                f"({phi_c}\u00d7{alpha1:.3f}\u00d7{fc}\u00d7{b})"
                f"  =  {a:.1f} mm\n"
                f"c = {a:.1f} / {beta1:.3f}  =  {c:.1f} mm\n"
                f"\u03b5t = 0.0035\u00d7({d:.1f}\u2212{c:.1f})/{c:.1f}"
                f"  =  {epsilon_t:.6f}\n"
                f"{ductility_str}"),
        "clause": "CSA A23.3-19 Clause 10.1.7",
    })

    # -----------------------------------------------------------------
    # STEP 10 — Factored moment resistance  (Clause 10.1.3)
    # -----------------------------------------------------------------
    Mr = phi_s * As_final * fy * (d - a / 2)

    ok_str = "\u2713 OK" if Mr >= Mf_Nmm else "\u2717 REDESIGN NEEDED"
    capacity_check = (f"Mr = {phi_s}\u00d7{As_final:.1f}\u00d7{fy}\u00d7"
                      f"({d:.1f}\u2212{a:.1f}/2)\n"
                      f"   = {Mr/1e6:.3f} kN\u00b7m\n"
                      f"Check: Mr ({Mr/1e6:.3f}) \u2265 Mf ({Mf:.3f})?"
                      f"  {ok_str}")

    steps.append({
        "step": 10,
        "title": "Factored Moment Resistance (Mr)",
        "formula": "Mr = \u03c6s As fy (d \u2212 a/2)",
        "calc": capacity_check,
        "clause": "CSA A23.3-19 Clause 10.1.3",
    })

    # -----------------------------------------------------------------
    # Rebar selection
    # -----------------------------------------------------------------
    rebar_opts = select_rebar(As_final, code="CSA")

    return {
        "code": "CSA A23.3-19",
        "Mu_kNm": Mf,
        "Mu_Nmm": Mf_Nmm,
        "d_mm": d,
        "As_req_mm2": As_req,
        "As_min_mm2": As_min,
        "As_max_mm2": As_max,
        "As_final_mm2": As_final,
        "rho": rho_req,
        "rho_min": rho_min,
        "rho_max": rho_max_for_check,
        "alpha1": alpha1,
        "beta1": beta1,
        "epsilon_t": epsilon_t,
        "ductility": ductility_str,
        "a_mm": a,
        "c_mm": c,
        "phi_Mn_kNm": Mr / 1e6,
        "phi_Mn_Nmm": Mr,
        "steps": steps,
        "rebar_options": rebar_opts,
        "status": "OK" if As_min <= As_req <= As_max else "CHECK_LIMITS",
    }


def _early_return(steps, Mf_Nmm, b, d, h, fc, fy, message):
    """Return a minimal result dict when the design cannot proceed."""
    return {
        "code": "CSA A23.3-19",
        "Mu_kNm": Mf_Nmm / 1e6,
        "Mu_Nmm": Mf_Nmm,
        "d_mm": d,
        "As_req_mm2": 0,
        "As_min_mm2": 0,
        "As_max_mm2": 0,
        "As_final_mm2": 0,
        "rho": 0,
        "rho_min": 0,
        "rho_max": 0,
        "alpha1": 0,
        "beta1": 0,
        "epsilon_t": 0,
        "ductility": "N/A",
        "a_mm": 0,
        "c_mm": 0,
        "phi_Mn_kNm": 0,
        "phi_Mn_Nmm": 0,
        "steps": steps,
        "rebar_options": [],
        "status": f"ERROR: {message}",
    }
