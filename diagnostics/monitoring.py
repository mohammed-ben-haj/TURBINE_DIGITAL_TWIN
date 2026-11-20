"""Indicateurs de surveillance exploratoires ; nécessitent calibration constructeur."""
import math

def estimate_surge_margin(pr_actual, corrected_flow, surge_line_pr=None):
    if pr_actual<=0 or corrected_flow<0: raise ValueError("Entrées invalides")
    # Sans carte constructeur, aucune marge au pompage crédible ne peut être annoncée.
    if surge_line_pr is None: return {'surge_margin_pct':None,'status':'UNAVAILABLE_NO_SURGE_MAP'}
    if surge_line_pr<=1: raise ValueError("Surge line PR doit être > 1")
    margin=(surge_line_pr-pr_actual)/surge_line_pr*100.0
    return {'surge_margin_pct':margin,'status':'LOW_MARGIN' if margin<10 else 'NORMAL'}

def estimate_emissions_placeholder(T_comb_K,P_comp_Pa,m_air,m_fuel):
    """Legacy exploratory index; not connected to the production calculation path.

    This is not an emissions model and must not be reported as NOx/CO mass rate.
    Retained for backward compatibility only; use validated chemistry plus
    analyzer measurements for engineering emissions assessment.
    """
    if min(T_comb_K,P_comp_Pa,m_air,m_fuel)<0: raise ValueError("Entrées négatives")
    far=m_fuel/max(m_air,1e-9)
    nox_index=max(0.0,math.exp(max(-20,min(20,(T_comb_K-1400)/180)))*(P_comp_Pa/1e5)**0.5)
    co_index=max(0.0,80*math.exp(max(-20,min(20,-(T_comb_K-1000)/180)))+200*max(0,far-0.04))
    return {'NOx_index':nox_index,'CO_index':co_index,'quality':'UNCALIBRATED_ESTIMATE'}
