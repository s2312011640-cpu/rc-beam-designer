"""
Rebar dimension and area tables for ACI 318-19 and CSA A23.3-19.

Provides bar diameters, cross-sectional areas, and utility functions
for selecting optimal rebar combinations given a required steel area.
"""

# ACI 318-19 rebar data: {designation: (diameter_mm, area_mm2)}
# Per ACI 318-19 Section 9.6.1, Table 20.2.2.4a
ACI_REBAR = {
    "#3":  (9.525,  71),
    "#4":  (12.7,   129),
    "#5":  (15.875, 199),
    "#6":  (19.05,  284),
    "#7":  (22.225, 387),
    "#8":  (25.4,   510),
    "#9":  (28.65,  645),
    "#10": (32.26,  819),
    "#11": (35.81,  1006),
}

# CSA A23.3-19 rebar data: {designation: (diameter_mm, area_mm2)}
CSA_REBAR = {
    "10M": (11.3, 100),
    "15M": (16.0, 200),
    "20M": (19.5, 300),
    "25M": (25.2, 500),
    "30M": (29.9, 700),
    "35M": (35.7, 1000),
}


def get_rebar(code):
    """Return the rebar dictionary for the given code ('ACI' or 'CSA')."""
    return ACI_REBAR if code == "ACI" else CSA_REBAR


def select_rebar(As_required, code="ACI", max_options=5,
                 max_bars_per_layer=8, min_bars=2):
    """
    Select practical rebar combinations to meet the required steel area.

    Prioritises larger bars to keep bar counts reasonable for
    constructability.  Very small bars (#3 / 10M) are only recommended
    when the required area is low.

    Parameters
    ----------
    As_required : float          Required steel area (mm2).
    code : str                   'ACI' or 'CSA'.
    max_options : int            Max rebar combinations to return.
    max_bars_per_layer : int     Max bars considered practical in one layer.
    min_bars : int               Minimum number of bars considered.

    Returns
    -------
    list of dict
        Each entry: {bar_size, count, total_area, area_per_bar, diameter}.
        Sorted by total_area ascending with best match first.
    """
    rebar = get_rebar(code)
    # Sort bars by area descending so we try larger bars first
    bars = sorted(rebar.items(), key=lambda x: -x[1][1])

    candidates = []
    for size, (dia, area) in bars:
        # Determine ideal count (ceiling division)
        count = max(min_bars, int(-(-As_required // area)))  # ceiling
        # Try a few sensible counts around the ideal
        for delta in (0, -1, +1, -2, +2):
            cnt = count + delta
            if cnt < min_bars or cnt > max_bars_per_layer:
                continue
            total = cnt * area
            # Only consider options that provide at least 95 % of required area
            if total < As_required * 0.95:
                continue
            # Penalise overly excessive area (> 1.6 x required)
            if total > As_required * 1.6:
                continue
            candidates.append({
                "bar_size": size,
                "count": cnt,
                "total_area": total,
                "area_per_bar": area,
                "diameter": dia,
            })

    if not candidates:
        # Fallback: pick the smallest bar that fits in max_bars
        bars_asc = sorted(rebar.items(), key=lambda x: x[1][1])
        for size, (dia, area) in bars_asc:
            for cnt in range(min_bars, max_bars_per_layer + 1):
                total = cnt * area
                if total >= As_required:
                    candidates.append({
                        "bar_size": size,
                        "count": cnt,
                        "total_area": total,
                        "area_per_bar": area,
                        "diameter": dia,
                    })
                    break

    if not candidates:
        # Absolute fallback — any single large bar
        size, (dia, area) = bars[0]
        cnt = max(1, int(-(-As_required // area)))
        candidates.append({
            "bar_size": size,
            "count": cnt,
            "total_area": cnt * area,
            "area_per_bar": area,
            "diameter": dia,
        })

    # Score: prefer combinations close to As_required
    def score(opt):
        ratio = opt["total_area"] / As_required
        if ratio < 0.95:
            return 1e9
        return ratio

    candidates.sort(key=score)

    # Deduplicate by bar_size
    seen = set()
    unique = []
    for c in candidates:
        if c["bar_size"] not in seen:
            seen.add(c["bar_size"])
            unique.append(c)

    return unique[:max_options]


def format_rebar_option(opt):
    """Return a readable string for a rebar option, e.g. '4-#8 (2040 mm2)'."""
    return f"{opt['count']}-{opt['bar_size']} ({opt['total_area']:.0f} mm\u00b2)"
