"""
ACI 318-19 reinforced concrete beam design calculations.

Each function references the applicable ACI 318-19 code clauses
so the user can cross-check every step of the design.
"""

from utils.rebar_table import ACI_REBAR, select_rebar


def design_beam(b, h, L, fc, fy, dead_load, live_load, cover,
                beam_type="simply_supported", bar_dia=20, stirrup_dia=10):
    """
    Design a rectangular beam per ACI 318-19.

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
    phi = 0.9                # flexure resistance factor (Section 21.2.2)
    ec_ult = 0.003           # ultimate concrete strain (Section 22.2.2.1)

    # -----------------------------------------------------------------
    # STEP 1 — Factored load  (Section 5.3.1)
    # -----------------------------------------------------------------
    wu = 1.2 * dead_load + 1.6 * live_load
    steps.append({
        "step": 1,
        "title": "Factored Load (wu)",
        "formula": "wu = 1.2 D + 1.6 L",
        "calc": f"wu = 1.2({dead_load}) + 1.6({live_load}) = {wu:.3f} kN/m",
        "clause": "ACI 318-19 Section 5.3.1",
    })

    # -----------------------------------------------------------------
    # STEP 2 — Maximum factored moment  (Section 8.3.3)
    # -----------------------------------------------------------------
    if beam_type == "simply_supported":
        Mu = wu * L ** 2 / 8
        form = "Mu = wu L\u00b2 / 8"
        clause = "ACI 318-19 Table 6.5.2 / Section 8.3.3 (simply supported)"
    elif beam_type == "cantilever":
        Mu = wu * L ** 2 / 2
        form = "Mu = wu L\u00b2 / 2"
        clause = "ACI 318-19 Section 8.3.3 (cantilever)"
    else:  # continuous
        Mu_neg = wu * L ** 2 / 10   # negative at first interior support
        Mu_pos = wu * L ** 2 / 16   # positive at midspan
        Mu = max(Mu_neg, Mu_pos)
        form = "Mu = max(wu L\u00b2/10, wu L\u00b2/16)"
        clause = "ACI 318-19 Section 8.3.3 (continuous – approximate moments)"

    Mu_Nmm = Mu * 1e6   # kN-m to N-mm
    steps.append({
        "step": 2,
        "title": "Maximum Factored Moment (Mu)",
        "formula": form,
        "calc": f"Mu = {Mu:.3f} kN\u00b7m  =  {Mu_Nmm:.2e} N\u00b7mm",
        "clause": clause,
    })

    # -----------------------------------------------------------------
    # STEP 3 — Effective depth  (Section 9.3.1.1)
    # -----------------------------------------------------------------
    d = h - cover - stirrup_dia - bar_dia / 2
    steps.append({
        "step": 3,
        "title": "Effective Depth (d)",
        "formula": "d = h \u2212 cover \u2212 stirrup_dia \u2212 bar_dia/2",
        "calc": f"d = {h} \u2212 {cover} \u2212 {stirrup_dia} \u2212 {bar_dia}/2"
                f"  =  {d:.1f} mm",
        "clause": "ACI 318-19 Section 9.3.1.1",
    })

    # -----------------------------------------------------------------
    # STEP 4 — Stress-block factor β₁  (Section 22.2.2.4.3)
    # -----------------------------------------------------------------
    if fc <= 28:
        beta1 = 0.85
    elif fc >= 55:
        beta1 = 0.65
    else:
        beta1 = 0.85 - 0.05 * (fc - 28) / 7
    beta1 = round(beta1, 3)
    steps.append({
        "step": 4,
        "title": "Stress-Block Factor (\u03b2\u2081)",
        "formula": "\u03b2\u2081 = 0.85  (f'c \u2264 28 MPa)\n"
                   "     \u03b2\u2081 = 0.85 \u2212 0.05(f'c\u221228)/7  (28 < f'c < 55 MPa)\n"
                   "     \u03b2\u2081 = 0.65  (f'c \u2265 55 MPa)",
        "calc": f"\u03b2\u2081 = {beta1}",
        "clause": "ACI 318-19 Section 22.2.2.4.3",
    })

    # -----------------------------------------------------------------
    # STEP 5 — Minimum reinforcement  (Section 9.6.1.2)
    # -----------------------------------------------------------------
    rho_min_tens = 0.25 * fc ** 0.5 / fy
    rho_min_abs = 1.4 / fy
    rho_min = max(rho_min_tens, rho_min_abs)
    As_min = rho_min * b * d
    steps.append({
        "step": 5,
        "title": "Minimum Reinforcement (\u03c1_min)",
        "formula": "\u03c1_min = max(0.25\u221af'c / fy,  1.4 / fy)",
        "calc": (f"\u03c1_min_tens = 0.25\u221a{fc} / {fy}  =  {rho_min_tens:.6f}\n"
                 f"\u03c1_min_abs  = 1.4 / {fy}            =  {rho_min_abs:.6f}\n"
                 f"\u03c1_min      = {rho_min:.6f}\n"
                 f"As_min = {rho_min:.6f} \u00d7 {b} \u00d7 {d:.1f}  =  {As_min:.1f} mm\u00b2"),
        "clause": "ACI 318-19 Section 9.6.1.2",
    })

    # -----------------------------------------------------------------
    # STEP 6 — Maximum reinforcement (tension-controlled limit)
    #          εt ≥ 0.005  (Table 18.2.1, Section 9.3.3.1)
    # -----------------------------------------------------------------
    rho_max = 0.85 * beta1 * fc / fy * ec_ult / (ec_ult + 0.005)
    As_max = rho_max * b * d
    steps.append({
        "step": 6,
        "title": "Maximum Reinforcement (\u03c1_max) for Tension-Controlled Section",
        "formula": "\u03c1_max = 0.85\u03b2\u2081f'c/fy \u00b7 \u03b5_cu / (\u03b5_cu + 0.005)",
        "calc": (f"\u03c1_max = 0.85\u00d7{beta1}\u00d7{fc}/{fy} \u00d7 {ec_ult}/({ec_ult}+0.005)\n"
                 f"       = {rho_max:.6f}\n"
                 f"As_max = {rho_max:.6f} \u00d7 {b} \u00d7 {d:.1f}  =  {As_max:.1f} mm\u00b2"),
        "clause": "ACI 318-19 Table 18.2.1, Section 9.3.3.1",
    })

    # -----------------------------------------------------------------
    # STEP 7 — Required reinforcement  (Section 22.2.2.4.1)
    # -----------------------------------------------------------------
    # Rn = Mu / (φ b d²)
    Rn = Mu_Nmm / (phi * b * d ** 2)

    # ρ = 0.85 f'c/fy (1 - √(1 - 2 Rn / (0.85 f'c)))
    radical = 1 - 2 * Rn / (0.85 * fc)

    if radical <= 0:
        # Section too small – return early
        return _early_return(steps, Mu_Nmm, b, d, h, fc, fy, "Section too small"
                             " — increase b, h, or fc. (2Rn/(0.85f'c) >= 1)")

    rho_req = 0.85 * fc / fy * (1 - radical ** 0.5)
    As_req = rho_req * b * d

    steps.append({
        "step": 7,
        "title": "Required Reinforcement (\u03c1_req)",
        "formula": "Rn = Mu / (\u03c6 b d\u00b2)\n"
                   "\u03c1_req = 0.85 f'c/fy (1 \u2212 \u221a(1 \u2212 2Rn/(0.85 f'c)))",
        "calc": (f"Rn = {Mu_Nmm:.2e} / ({phi} \u00d7 {b} \u00d7 {d:.1f}\u00b2)"
                f"  =  {Rn:.4f} MPa\n"
                f"\u03c1_req = 0.85\u00d7{fc}/{fy} \u00d7 (1 \u2212 "
                f"\u221a(1 \u2212 2\u00d7{Rn:.4f}/(0.85\u00d7{fc})))\n"
                f"       = {rho_req:.6f}\n"
                f"As_req = {rho_req:.6f} \u00d7 {b} \u00d7 {d:.1f}"
                f"  =  {As_req:.1f} mm\u00b2"),
        "clause": "ACI 318-19 Section 22.2.2.4.1 (strain compatibility)",
    })

    # -----------------------------------------------------------------
    # STEP 8 — Apply limits and select final As
    # -----------------------------------------------------------------
    As_final = As_req
    limit_note = ""
    if As_req < As_min:
        As_final = As_min
        limit_note = (f"As_req < As_min \u2192 use As_min. "
                      f"As = {As_min:.1f} mm\u00b2")
    elif As_req > As_max:
        As_final = As_max
        limit_note = (f"As_req > As_max \u2192 section over-reinforced. "
                      f"As limited to {As_max:.1f} mm\u00b2. "
                      "Increase section size.")
    else:
        limit_note = (f"As_min \u2264 As_req \u2264 As_max  \u2713  "
                      f"As = {As_req:.1f} mm\u00b2")

    steps.append({
        "step": 8,
        "title": "Check Reinforcement Limits",
        "formula": "As_min \u2264 As \u2264 As_max",
        "calc": limit_note,
        "clause": "ACI 318-19 Sections 9.6.1.2 (min), 9.3.3.1 / Table 18.2.1 (max)",
    })

    # -----------------------------------------------------------------
    # STEP 9 — Stress-block depth, neutral axis, steel strain
    # -----------------------------------------------------------------
    a = As_final * fy / (0.85 * fc * b)
    c = a / beta1
    if c > 0:
        epsilon_t = ec_ult * (d - c) / c
    else:
        epsilon_t = 0.050  # very large strain

    if epsilon_t >= 0.005:
        ductility_str = "Tension-controlled (ductile) \u2713 \u03c6 = 0.9"
    elif epsilon_t >= 0.004:
        ductility_str = "Transition zone \u2014 \u03c6 reduced per Section 21.2.2"
    else:
        ductility_str = "Compression-controlled \u2014 brittle; redesign recommended"

    steps.append({
        "step": 9,
        "title": "Neutral Axis & Steel Strain",
        "formula": "a = As fy / (0.85 f'c b)\n"
                   "c = a / \u03b2\u2081\n"
                   "\u03b5t = 0.003 (d \u2212 c) / c",
        "calc": (f"a = {As_final:.1f}\u00d7{fy} / (0.85\u00d7{fc}\u00d7{b})"
                f"  =  {a:.1f} mm\n"
                f"c = {a:.1f} / {beta1}  =  {c:.1f} mm\n"
                f"\u03b5t = 0.003\u00d7({d:.1f}\u2212{c:.1f})/{c:.1f}"
                f"  =  {epsilon_t:.6f}\n"
                f"{ductility_str}"),
        "clause": "ACI 318-19 Section 22.2.2.1, Table 18.2.1",
    })

    # -----------------------------------------------------------------
    # STEP 10 — Nominal / design moment capacity  (Section 22.3.1.1)
    # -----------------------------------------------------------------
    Mn = As_final * fy * (d - a / 2)
    phi_Mn = phi * Mn

    ok_str = "\u2713 OK" if phi_Mn >= Mu_Nmm else "\u2717 REDESIGN NEEDED"
    capacity_check = (f"Mn = {As_final:.1f}\u00d7{fy}\u00d7({d:.1f}\u2212{a:.1f}/2)"
                      f"  =  {Mn/1e6:.3f} kN\u00b7m\n"
                      f"\u03c6Mn = {phi}\u00d7{Mn/1e6:.3f}"
                      f"  =  {phi_Mn/1e6:.3f} kN\u00b7m\n"
                      f"Check: \u03c6Mn ({phi_Mn/1e6:.3f}) \u2265 Mu ({Mu:.3f})?"
                      f"  {ok_str}")

    steps.append({
        "step": 10,
        "title": "Design Moment Capacity (\u03c6Mn)",
        "formula": "Mn = As fy (d \u2212 a/2)\n"
                   "\u03c6Mn = \u03c6 Mn",
        "calc": capacity_check,
        "clause": "ACI 318-19 Section 22.3.1.1",
    })

    # -----------------------------------------------------------------
    # Rebar selection
    # -----------------------------------------------------------------
    rebar_opts = select_rebar(As_final, code="ACI")

    return {
        "code": "ACI 318-19",
        "Mu_kNm": Mu,
        "Mu_Nmm": Mu_Nmm,
        "d_mm": d,
        "As_req_mm2": As_req,
        "As_min_mm2": As_min,
        "As_max_mm2": As_max,
        "As_final_mm2": As_final,
        "rho": rho_req,
        "rho_min": rho_min,
        "rho_max": rho_max,
        "beta1": beta1,
        "epsilon_t": epsilon_t,
        "ductility": ductility_str,
        "a_mm": a,
        "c_mm": c,
        "phi_Mn_kNm": phi_Mn / 1e6,
        "phi_Mn_Nmm": phi_Mn,
        "steps": steps,
        "rebar_options": rebar_opts,
        "status": "OK" if As_min <= As_req <= As_max else "CHECK_LIMITS",
    }


def _early_return(steps, Mu_Nmm, b, d, h, fc, fy, message):
    """Return a minimal result dict when the design cannot proceed."""
    return {
        "code": "ACI 318-19",
        "Mu_kNm": Mu_Nmm / 1e6,
        "Mu_Nmm": Mu_Nmm,
        "d_mm": d,
        "As_req_mm2": 0,
        "As_min_mm2": 0,
        "As_max_mm2": 0,
        "As_final_mm2": 0,
        "rho": 0,
        "rho_min": 0,
        "rho_max": 0,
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
