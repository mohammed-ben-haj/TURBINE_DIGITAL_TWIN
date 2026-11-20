"""H-100 reference modules; not OEM-calibrated or industrially qualified."""
from .mechanical_drive import H100MechanicalDriveTwin, H100_VARIANTS, H100_ARCHITECTURE, ISO_REFERENCE
from .thermodynamic_coupling import H100GasPathPoint, H100ThermodynamicCoupler

__all__ = [
    "H100MechanicalDriveTwin", "H100_VARIANTS", "H100_ARCHITECTURE", "ISO_REFERENCE",
    "H100GasPathPoint", "H100ThermodynamicCoupler",
]
