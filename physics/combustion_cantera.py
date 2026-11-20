"""Real Cantera CRN for natural-gas combustion using GRI-Mech 3.0.

The PFR is represented by a cascade of ideal-gas, constant-pressure stirred
reactors (CSTRs). This is a controlled finite-volume approximation to plug flow,
not a one-dimensional flame/CFD calculation. Cantera is required; no empirical
emissions fallback is performed silently.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import math
from typing import Dict, Any, Optional

DEFAULT_FUEL = "CH4:0.95, C2H6:0.03, C3H8:0.01, N2:0.01"
DEFAULT_OXIDIZER = "O2:1.0, N2:3.76"

@dataclass(frozen=True)
class CanteraCombustionInput:
    p_in_pa: float
    t_in_k: float
    mass_flow_fuel_kg_s: float
    mass_flow_air_kg_s: float
    v_wsr_m3: float = 0.045
    v_pfr_m3: float = 0.120
    pfr_cells: int = 20
    primary_air_fraction: float = 0.30
    fuel: str = DEFAULT_FUEL
    oxidizer: str = DEFAULT_OXIDIZER
    mechanism: str = "gri30.yaml"
    max_steps: int = 50000

    def validate(self):
        vals=(self.p_in_pa,self.t_in_k,self.mass_flow_fuel_kg_s,self.mass_flow_air_kg_s,
              self.v_wsr_m3,self.v_pfr_m3)
        if not all(math.isfinite(float(x)) for x in vals):
            raise ValueError("Cantera combustion inputs must be finite")
        if self.p_in_pa<=0 or self.t_in_k<=0 or self.mass_flow_fuel_kg_s<0 or self.mass_flow_air_kg_s<=0:
            raise ValueError("Non-physical Cantera combustion boundary conditions")
        if self.v_wsr_m3<=0 or self.v_pfr_m3<=0:
            raise ValueError("WSR/PFR volumes must be positive")
        if not 2 <= int(self.pfr_cells) <= 200:
            raise ValueError("pfr_cells must be in [2, 200] to bound computation")
        if not 100 <= int(self.max_steps) <= 200000:
            raise ValueError("max_steps must be in [100, 200000] to bound computation")
        if not 0.05 <= self.primary_air_fraction <= 0.80:
            raise ValueError("primary_air_fraction must be in [0.05, 0.80]")
        if not self.fuel.strip() or not self.oxidizer.strip():
            raise ValueError("Fuel and oxidizer compositions must be specified")

@dataclass(frozen=True)
class CanteraCombustionOutput:
    t_wsr_k: float
    t_pfr_out_k: float
    phi: float
    phi_overall: float
    primary_air_flow_kg_s: float
    dilution_air_flow_kg_s: float
    residence_time_wsr_s: float
    residence_time_pfr_s: float
    no_ppm_dry: float
    no2_ppm_dry: float
    nox_ppm_dry: float
    co_ppm_dry: float
    o2_dry_percent: float
    nox_ppm_15o2: Optional[float]
    co_ppm_15o2: Optional[float]
    species_mole_fractions: Dict[str,float]
    species_mass_fractions: Dict[str,float]
    mechanism: str
    cantera_version: str
    pfr_cells: int
    solver_status: str
    element_balance_relative_error: Dict[str,float]
    element_balance_tolerance: float
    element_balance_status: str
    energy_in_w: float
    energy_out_w: float
    energy_residual_w: float
    energy_residual_pct: float
    warnings: tuple[str,...]

    def to_dict(self):
        return asdict(self)

class CanteraGRI30CRN:
    """Steady WSR followed by a PFR approximated by N CSTR cells."""
    def __init__(self, mechanism: str="gri30.yaml", residual_threshold: float=1e-9):
        try:
            import cantera as ct
        except ImportError as exc:
            raise ImportError("Cantera est requis pour le mode cinétique réel. Installez requirements.txt (cantera>=3.0). Aucun fallback empirique n'est activé.") from exc
        self.ct=ct
        self.mechanism=mechanism
        self.residual_threshold=float(residual_threshold)
        probe=ct.Solution(mechanism)
        if not ("CH4" in probe.species_names and "NO" in probe.species_names and "CO" in probe.species_names):
            raise ValueError(f"Le mécanisme {mechanism} ne contient pas les espèces requises CH4, NO, CO")

    def _steady_cstr(self, feed_state, mdot: float, volume: float, max_steps: int, initial_state=None):
        ct=self.ct
        # feed_state = (T, P, Y, mechanism)
        gas_in=ct.Solution(self.mechanism)
        gas_in.TPY=feed_state[0],feed_state[1],feed_state[2]
        reactor_gas=ct.Solution(self.mechanism)
        init=initial_state or feed_state
        reactor_gas.TPY=init[0],init[1],init[2]
        exhaust_gas=ct.Solution(self.mechanism)
        exhaust_gas.TPY=feed_state[0],feed_state[1],feed_state[2]
        inlet=ct.Reservoir(gas_in)
        exhaust=ct.Reservoir(exhaust_gas)
        reactor=ct.IdealGasConstPressureReactor(reactor_gas, energy="on", volume=float(volume))
        mfc_in=ct.MassFlowController(inlet,reactor,mdot=float(mdot))
        mfc_out=ct.MassFlowController(reactor,exhaust,mdot=float(mdot))
        net=ct.ReactorNet([reactor])
        net.rtol=1e-9
        net.atol=1e-18
        net.advance_to_steady_state(max_steps=int(max_steps), residual_threshold=self.residual_threshold)
        phase=reactor.thermo
        state=(float(phase.T),float(phase.P),phase.Y.copy())
        # Actual residence time from reactor inventory / imposed mass flow.
        tau=float(reactor.mass)/float(mdot)
        return state,tau

    def _pfr_cell_with_air_injection(self, product_state, product_mdot, air_state, air_mdot, volume, max_steps):
        """One stirred PFR cell with a distributed dilution-air side injection."""
        ct=self.ct
        prod=ct.Solution(self.mechanism); prod.TPY=product_state[0],product_state[1],product_state[2]
        air=ct.Solution(self.mechanism); air.TPY=air_state[0],air_state[1],air_state[2]
        total=product_mdot+air_mdot
        if total<=0: raise ValueError("PFR cell has zero inlet flow")
        ymix=(product_mdot*prod.Y+air_mdot*air.Y)/total
        hmix=(product_mdot*prod.enthalpy_mass+air_mdot*air.enthalpy_mass)/total
        mixed=ct.Solution(self.mechanism)
        mixed.TPY=product_state[0],product_state[1],ymix
        mixed.HP=hmix,product_state[1]
        product_res=ct.Reservoir(prod)
        air_res=ct.Reservoir(air)
        exhaust_gas=ct.Solution(self.mechanism); exhaust_gas.TPY=mixed.T,mixed.P,mixed.Y
        exhaust=ct.Reservoir(exhaust_gas)
        reactor=ct.IdealGasConstPressureReactor(mixed,energy="on",volume=float(volume))
        mfc_product=ct.MassFlowController(product_res,reactor,mdot=float(product_mdot))
        mfc_air=ct.MassFlowController(air_res,reactor,mdot=float(air_mdot))
        mfc_out=ct.MassFlowController(reactor,exhaust,mdot=float(total))
        net=ct.ReactorNet([reactor]); net.rtol=1e-9; net.atol=1e-18
        net.advance_to_steady_state(max_steps=int(max_steps),residual_threshold=self.residual_threshold)
        phase=reactor.thermo
        state=(float(phase.T),float(phase.P),phase.Y.copy())
        return state,float(reactor.mass)/total

    @staticmethod
    def _ppm_dry(gas, species):
        xh2o=float(gas.X[gas.species_index("H2O")]) if "H2O" in gas.species_names else 0.0
        dry=max(1e-15,1.0-xh2o)
        return sum(float(gas.X[gas.species_index(s)]) for s in species if s in gas.species_names)/dry*1e6

    def solve(self, inp: CanteraCombustionInput) -> CanteraCombustionOutput:
        inp.validate(); ct=self.ct
        if inp.mechanism != self.mechanism:
            raise ValueError(f"Input mechanism {inp.mechanism!r} differs from loaded mechanism {self.mechanism!r}")
        gas=ct.Solution(self.mechanism)
        afr_st=gas.stoich_air_fuel_ratio(inp.fuel,inp.oxidizer,basis="mole")
        m_primary=inp.mass_flow_air_kg_s*inp.primary_air_fraction
        m_dilution=inp.mass_flow_air_kg_s-m_primary
        phi_primary=(inp.mass_flow_fuel_kg_s/m_primary)*afr_st
        phi_overall=(inp.mass_flow_fuel_kg_s/inp.mass_flow_air_kg_s)*afr_st
        mdot_wsr=inp.mass_flow_fuel_kg_s+m_primary
        gas.TP=inp.t_in_k,inp.p_in_pa
        gas.set_equivalence_ratio(phi_primary,fuel=inp.fuel,oxidizer=inp.oxidizer,basis="mole")
        fresh_state=(float(gas.T),float(gas.P),gas.Y.copy())
        # Hot-start the WSR on the reacting branch. This is a numerical ignition seed,
        # not a continuous heat source: the final state is a steady open-reactor solution.
        burned_seed=ct.Solution(self.mechanism); burned_seed.TPY=fresh_state[0],fresh_state[1],fresh_state[2]
        burned_seed.equilibrate("HP")
        seed_state=(float(burned_seed.T),float(burned_seed.P),burned_seed.Y.copy())
        wsr_state,tau_wsr=self._steady_cstr(fresh_state,mdot_wsr,inp.v_wsr_m3,inp.max_steps,initial_state=seed_state)
        # Dilution air is injected progressively along a finite cascade of CSTR cells.
        air=ct.Solution(self.mechanism); air.TP=inp.t_in_k,inp.p_in_pa; air.X=inp.oxidizer
        air_state=(float(air.T),float(air.P),air.Y.copy())
        pfr_state=wsr_state
        product_mdot=mdot_wsr
        tau_pfr=0.0
        cell_volume=inp.v_pfr_m3/int(inp.pfr_cells)
        air_per_cell=m_dilution/int(inp.pfr_cells)
        for _ in range(int(inp.pfr_cells)):
            pfr_state,tau=self._pfr_cell_with_air_injection(pfr_state,product_mdot,air_state,air_per_cell,cell_volume,inp.max_steps)
            tau_pfr+=tau
            product_mdot+=air_per_cell
        out=ct.Solution(self.mechanism)
        out.TPY=pfr_state[0],pfr_state[1],pfr_state[2]
        wsr_temp=wsr_state[0]
        # Open-system first-law audit across the complete WSR + staged-air PFR.
        # Cantera enthalpies include species formation enthalpies: do NOT add LHV
        # a second time. No wall heat loss is represented in this CRN.
        fresh=ct.Solution(self.mechanism); fresh.TPY=fresh_state[0],fresh_state[1],fresh_state[2]
        dilution=ct.Solution(self.mechanism); dilution.TPY=air_state[0],air_state[1],air_state[2]
        energy_in=mdot_wsr*float(fresh.enthalpy_mass)+m_dilution*float(dilution.enthalpy_mass)
        energy_out=(inp.mass_flow_fuel_kg_s+inp.mass_flow_air_kg_s)*float(out.enthalpy_mass)
        energy_residual=energy_in-energy_out
        energy_residual_pct=100.0*abs(energy_residual)/max(abs(energy_in),1.0)
        no=self._ppm_dry(out,("NO",)); no2=self._ppm_dry(out,("NO2",))
        nox=no+no2; co=self._ppm_dry(out,("CO",))
        o2=100.0*float(out.X[out.species_index("O2")])/(1.0-float(out.X[out.species_index("H2O")])) if "O2" in out.species_names else 0.0
        # Reference correction valid for dry O2 reference basis; do not extrapolate denominator through zero.
        denom=20.9-o2
        correction_undefined = denom<=0.05
        if correction_undefined:
            nox15=co15=None
        else:
            factor=(20.9-15.0)/denom
            nox15=nox*factor; co15=co*factor
        warnings=[]
        if correction_undefined:
            warnings.append("Dry-O2 correction to 15% is undefined because the exhaust O2 denominator is too small.")
        if inp.p_in_pa>10.0*ct.one_atm:
            warnings.append("Pressure exceeds 10 atm: GRI-Mech 3.0 is being used outside a commonly cited validation range; verify against turbine-specific data/mechanism.")
        if not 1000.0<=wsr_temp<=2500.0 or not 1000.0<=out.T<=2500.0:
            warnings.append("Temperature outside the commonly cited 1000-2500 K GRI-Mech application range.")
        if phi_overall<0.1 or phi_overall>5.0:
            warnings.append("Equivalence ratio outside the commonly cited GRI-Mech premixed range 0.1-5.")
        # Independent elemental mass-flow closure across fuel + all combustion air.
        fuel_in=ct.Solution(self.mechanism); fuel_in.TPX=inp.t_in_k,inp.p_in_pa,inp.fuel
        air_in=ct.Solution(self.mechanism); air_in.TPX=inp.t_in_k,inp.p_in_pa,inp.oxidizer
        element_errors={}
        mdot_total=inp.mass_flow_fuel_kg_s+inp.mass_flow_air_kg_s
        for element in ("C","H","O","N"):
            if element not in out.element_names:
                continue
            fin=(inp.mass_flow_fuel_kg_s*float(fuel_in.elemental_mass_fraction(element))+
                 inp.mass_flow_air_kg_s*float(air_in.elemental_mass_fraction(element)))
            fout=mdot_total*float(out.elemental_mass_fraction(element))
            element_errors[element]=abs(fout-fin)/max(abs(fin),abs(fout),1e-12)
        names=out.species_names
        xdict={s:float(out.X[i]) for i,s in enumerate(names) if out.X[i]>1e-12}
        ydict={s:float(out.Y[i]) for i,s in enumerate(names) if out.Y[i]>1e-12}
        return CanteraCombustionOutput(
            t_wsr_k=wsr_temp,t_pfr_out_k=float(out.T),phi=float(phi_primary),phi_overall=float(phi_overall),
            primary_air_flow_kg_s=float(m_primary),dilution_air_flow_kg_s=float(m_dilution),
            residence_time_wsr_s=tau_wsr,residence_time_pfr_s=tau_pfr,
            no_ppm_dry=no,no2_ppm_dry=no2,nox_ppm_dry=nox,co_ppm_dry=co,
            o2_dry_percent=o2,nox_ppm_15o2=nox15,co_ppm_15o2=co15,
            species_mole_fractions=xdict,species_mass_fractions=ydict,
            mechanism=self.mechanism,cantera_version=ct.__version__,pfr_cells=int(inp.pfr_cells),
            solver_status="STEADY_WSR_PLUS_CSTR_CASCADE_PFR",
            element_balance_relative_error=element_errors,
            element_balance_tolerance=1.0e-6,
            element_balance_status=("ELEMENTAL_BALANCE_PASS" if element_errors and max(element_errors.values())<=1.0e-6 else "ELEMENTAL_BALANCE_FAIL"),
            energy_in_w=float(energy_in),energy_out_w=float(energy_out),
            energy_residual_w=float(energy_residual),energy_residual_pct=float(energy_residual_pct),
            warnings=tuple(warnings))

    def mix_cooling_air(self, *, hot_temperature_k: float, pressure_pa: float,
                        hot_mass_flow_kg_s: float, hot_mass_fractions: Dict[str,float],
                        cooling_air_mass_flow_kg_s: float, cooling_air_temperature_k: float):
        """Adiabatic enthalpy-conserving mixing of products and compressor bleed air."""
        ct=self.ct
        if min(hot_temperature_k,pressure_pa,cooling_air_temperature_k)<=0 or min(hot_mass_flow_kg_s,cooling_air_mass_flow_kg_s)<0:
            raise ValueError("Invalid cooling mixing state")
        hot=ct.Solution(self.mechanism); hot.TPY=hot_temperature_k,pressure_pa,hot_mass_fractions
        air=ct.Solution(self.mechanism); air.TP=cooling_air_temperature_k,pressure_pa
        air.X="O2:1.0,N2:3.76"
        total=hot_mass_flow_kg_s+cooling_air_mass_flow_kg_s
        if total<=0: raise ValueError("Zero mixed mass flow")
        y=(hot_mass_flow_kg_s*hot.Y+cooling_air_mass_flow_kg_s*air.Y)/total
        h=(hot_mass_flow_kg_s*hot.enthalpy_mass+cooling_air_mass_flow_kg_s*air.enthalpy_mass)/total
        mixed=ct.Solution(self.mechanism); mixed.TPY=hot_temperature_k,pressure_pa,y; mixed.HP=h,pressure_pa
        energy_in=hot_mass_flow_kg_s*hot.enthalpy_mass+cooling_air_mass_flow_kg_s*air.enthalpy_mass
        energy_out=total*mixed.enthalpy_mass
        return {"temperature_k":float(mixed.T),"pressure_pa":float(mixed.P),
                "mass_flow_kg_s":float(total),"mass_residual_kg_s":float(hot_mass_flow_kg_s+cooling_air_mass_flow_kg_s-total),
                "enthalpy_j_kg":float(mixed.enthalpy_mass),"energy_residual_w":float(energy_in-energy_out),
                "mass_fractions":{s:float(mixed.Y[i]) for i,s in enumerate(mixed.species_names) if mixed.Y[i]>1e-12}}
