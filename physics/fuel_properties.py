"""Fuel-property calculations from declared gas composition (not inferred from power data)."""
from __future__ import annotations
import math

# Lower heating values at reference conditions, MJ/kg; approximate pure-species values.
_SPECIES = {
    "CH4": (16.043, 50.0), "C2H6": (30.070, 47.5), "C3H8": (44.097, 46.35),
    "C4H10": (58.124, 45.7), "H2": (2.016, 120.0), "CO": (28.010, 10.1),
    "CO2": (44.009, 0.0), "N2": (28.014, 0.0), "O2": (31.998, 0.0),
}

def estimate_gas_lhv_mj_kg(mole_fractions: dict[str, float]) -> dict:
    """Return mass-weighted LHV from a complete declared gas mole composition.

    The function does not estimate composition from operating measurements. The
    supplied fractions must sum to one; unknown species are rejected.
    """
    if not isinstance(mole_fractions, dict) or not mole_fractions:
        raise ValueError("A non-empty gas mole-fraction mapping is required")
    fractions = {}
    for species, value in mole_fractions.items():
        key = str(species).strip().upper()
        x = float(value)
        if key not in _SPECIES:
            raise ValueError(f"Unsupported fuel species: {species}")
        if not math.isfinite(x) or x < 0:
            raise ValueError(f"Invalid mole fraction for {species}")
        fractions[key] = x
    total = sum(fractions.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"Mole fractions must sum to 1 (received {total:.8g})")
    mean_mw = sum(x * _SPECIES[s][0] for s, x in fractions.items())
    if mean_mw <= 0:
        raise ValueError("Mixture molecular weight must be positive")
    mass_fractions = {s: x * _SPECIES[s][0] / mean_mw for s, x in fractions.items()}
    lhv = sum(mass_fractions[s] * _SPECIES[s][1] for s in fractions)
    return {
        "lhv_mj_kg": lhv,
        "mean_molecular_weight_kg_kmol": mean_mw,
        "mass_fractions": mass_fractions,
        "mole_fractions": fractions,
        "method": "SPECIES_LHV_MASS_WEIGHTED_FROM_DECLARED_MOLE_COMPOSITION",
        "status": "COMPOSITION_BASED_ESTIMATE_NOT_CALORIMETER_MEASUREMENT",
        "uncertainty": "Not quantified; species LHV and composition uncertainty must be supplied separately.",
    }

def estimate_gas_lhv_from_string(composition: str) -> dict:
    """Parse Cantera-style ``CH4:0.95, C2H6:0.05`` mole composition."""
    if not isinstance(composition, str) or not composition.strip():
        raise ValueError("Fuel composition string is required")
    parsed = {}
    for token in composition.split(","):
        parts = token.strip().split(":")
        if len(parts) != 2 or not parts[0].strip():
            raise ValueError(f"Invalid fuel composition token: {token}")
        key = parts[0].strip().upper()
        if key in parsed: raise ValueError(f"Duplicate fuel species: {key}")
        parsed[key] = float(parts[1])
    return estimate_gas_lhv_mj_kg(parsed)
