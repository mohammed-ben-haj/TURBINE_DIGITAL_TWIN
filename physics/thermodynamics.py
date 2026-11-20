"""Propriétés thermodynamiques simplifiées à Cp(T) variable.
Les corrélations sont des approximations d'ingénierie et doivent être remplacées
par des données validées pour une turbine et un combustible identifiés.
"""
import math

class FluidThermodynamics:
    R_AIR = 287.05
    R_GAS = 289.0
    T_REF = 298.15

    @staticmethod
    def _check_temperature(T, lo=200.0, hi=2200.0):
        T=float(T)
        if not math.isfinite(T) or not lo <= T <= hi:
            raise ValueError(f"Température hors domaine [{lo}, {hi}] K: {T}")
        return T

    @classmethod
    def cp_air(cls,T):
        t=cls._check_temperature(T,200.0,1400.0); x=t-300.0
        cp=1005.0+0.05*x+1.5e-4*x*x
        if not math.isfinite(cp) or cp <= cls.R_AIR:
            raise ValueError("Cp air non physique: Cp doit être fini et supérieur à R_air")
        return cp

    @classmethod
    def cp_gas(cls,T):
        t=cls._check_temperature(T,300.0,2200.0); x=t-900.0
        cp=1150.0+0.18*x-2.5e-5*x*x
        if not math.isfinite(cp) or cp <= cls.R_GAS:
            raise ValueError("Cp gaz non physique: Cp doit être fini et supérieur à R_gaz")
        return cp

    @classmethod
    def gamma_air(cls,T):
        cp=cls.cp_air(T); return cp/(cp-cls.R_AIR)

    @classmethod
    def gamma_gas(cls,T):
        cp=cls.cp_gas(T); return cp/(cp-cls.R_GAS)

    @classmethod
    def enthalpy_air(cls,T):
        T=cls._check_temperature(T,200.0,1400.0)
        def F(t):
            x=t-300.0; return 1005*x+0.025*x*x+5e-5*x**3
        return F(T)-F(cls.T_REF)

    @classmethod
    def enthalpy_gas(cls,T):
        # Domaine cohérent avec Cp_gas et les inversions utilisées dans le cycle.
        T=cls._check_temperature(T,cls.T_REF,2200.0)
        def F(t):
            x=t-900.0; return 1150*x+0.09*x*x-(2.5e-5/3.0)*x**3
        return F(T)-F(cls.T_REF)

    @classmethod
    def _invert_monotone(cls, target, hfun, cpfun, lo, hi, tol=1e-7, max_iter=100):
        target=float(target)
        if not math.isfinite(target) or not math.isfinite(tol) or tol <= 0 or int(max_iter) < 1:
            raise ValueError("Cible ou tolérance d'inversion thermodynamique invalide")
        hlo,hhi=hfun(lo),hfun(hi)
        if not math.isfinite(target) or target < hlo or target > hhi:
            raise ValueError(f"Enthalpie hors domaine [{hlo:.6g}, {hhi:.6g}] J/kg")
        for _ in range(max_iter):
            mid=0.5*(lo+hi); err=hfun(mid)-target
            if abs(err)<=tol or hi-lo<1e-9: return mid
            if err>0: hi=mid
            else: lo=mid
        return 0.5*(lo+hi)

    @classmethod
    def temp_from_enthalpy_air(cls,h,T_guess=400.0):
        return cls._invert_monotone(h,cls.enthalpy_air,cls.cp_air,200.0,1400.0)

    @classmethod
    def temp_from_enthalpy_gas(cls,h_target,T_guess=1200.0,tol=1e-7,max_iter=100):
        return cls._invert_monotone(h_target,cls.enthalpy_gas,cls.cp_gas,cls.T_REF,2200.0,tol,max_iter)

    @staticmethod
    def _entropy_integral(cp_function,T1,T2,intervals=40):
        T1,T2=float(T1),float(T2)
        if not all(map(math.isfinite,(T1,T2))) or T1<=0 or T2<=0:
            raise ValueError("Températures invalides pour l'intégrale entropique")
        # Primitives analytiques exactes des corrélations Cp(T) codées ci-dessus.
        owner=getattr(cp_function,"__self__",None)
        name=getattr(cp_function,"__name__","")
        if owner is not None and name=="cp_air":
            F=lambda t:1003.5*math.log(t)-0.04*t+0.000075*t*t
            return F(T2)-F(T1)
        if owner is not None and name=="cp_gas":
            F=lambda t:967.75*math.log(t)+0.225*t-1.25e-5*t*t
            return F(T2)-F(T1)
        n=max(2,int(intervals)); n += n%2; h=(T2-T1)/n
        total=cp_function(T1)/T1+cp_function(T2)/T2
        for i in range(1,n): total+=(4 if i%2 else 2)*cp_function(T1+i*h)/(T1+i*h)
        return total*h/3.0

    @classmethod
    def entropy_integral_air(cls,T1,T2,intervals=120):
        return cls._entropy_integral(cls.cp_air,T1,T2,intervals)

    @classmethod
    def entropy_integral_gas(cls,T1,T2,intervals=120):
        return cls._entropy_integral(cls.cp_gas,T1,T2,intervals)

    @classmethod
    def _temp_from_entropy(cls,T_in,pressure_ratio,cpfun,R,lower,upper):
        T_in=float(T_in); pr=float(pressure_ratio)
        if not math.isfinite(T_in+pr) or not lower<=T_in<=upper or pr<1.0:
            raise ValueError("Conditions isentropiques hors domaine")
        if pr<=1.0+1e-12: return T_in
        target=R*math.log(pr); lo,hi=lower,T_in
        if cls._entropy_integral(cpfun,lo,T_in)<target:
            raise ValueError("Rapport de pression hors domaine thermodynamique")
        for _ in range(100):
            mid=0.5*(lo+hi)
            if cls._entropy_integral(cpfun,mid,T_in)>target: lo=mid
            else: hi=mid
            if hi-lo<1e-8: break
        return 0.5*(lo+hi)

    @classmethod
    def temp_from_entropy_air(cls,T_in,pressure_ratio):
        T_in=float(T_in); pr=float(pressure_ratio)
        if not math.isfinite(T_in+pr) or not 200.0<=T_in<=1400.0 or pr<1.0:
            raise ValueError("Conditions isentropiques compresseur hors domaine")
        if pr<=1.0+1e-12: return T_in
        target=cls.R_AIR*math.log(pr); lo,hi=T_in,1400.0
        if cls._entropy_integral(cls.cp_air,T_in,hi)<target:
            raise ValueError("Rapport de pression compresseur hors domaine")
        for _ in range(100):
            mid=0.5*(lo+hi)
            if cls._entropy_integral(cls.cp_air,T_in,mid)<target: lo=mid
            else: hi=mid
            if hi-lo<1e-8: break
        return 0.5*(lo+hi)

    @classmethod
    def temp_from_entropy_gas(cls,T_in,pressure_ratio,tol=1e-7,max_iter=100):
        return cls._temp_from_entropy(T_in,pressure_ratio,cls.cp_gas,cls.R_GAS,300.0,2200.0)
