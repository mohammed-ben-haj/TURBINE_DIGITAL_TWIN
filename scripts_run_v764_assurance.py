#!/usr/bin/env python3
"""Generate a reproducible V7.6.4 assurance status report without synthetic H-100 claims."""
from pathlib import Path
import json
from validation_v764.physical_audit import mass_flow_closure
from h100.mechanical_drive import H100_VARIANTS

root=Path(__file__).resolve().parent
report={
 "release":"7.6.4-ENGINEERING-ASSURANCE",
 "status":"RESEARCH_PROTOTYPE_NOT_INDUSTRIALLY_QUALIFIED",
 "h100_variants":{},
 "mass_balance_example":"NOT_RUN_NO_SYNCHRONIZED_H100_FLOW_DATA",
 "validation_boundary":{
  "software_tests":"Automated tests assess implementation behavior only.",
  "public_datasets":"SMART-GTPP and UCI datasets remain separate non-H100 machines.",
  "h100_calibration":"NOT_PERFORMED_NO_H100_SCADA_OR_OEM_MAPS",
  "independent_h100_validation":"NOT_PERFORMED",
  "industrial_qualification":"NOT_CLAIMED"
 },
 "new_tools":["explicit two-section mass-flow closure with missing-flow status","SCADA row quality audit","seeded Monte Carlo uncertainty propagation"]
}
for name,spec in H100_VARIANTS.items():
    report["h100_variants"][name]={"rated_lp_speed_rpm":spec["rated_lp_speed_rpm"],"rated_hp_speed_rpm":spec["rated_hp_speed_rpm"],"rated_output_kw":spec["rated_output_kw"],"source_status":"OEM_PUBLISHED_REFERENCE_AS_REGISTERED_NOT_CALIBRATION"}
out=root/"reports"/"v764_assurance"; out.mkdir(parents=True,exist_ok=True)
(out/"assurance_status.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
lines=["# V7.6.4 — Dossier d'assurance technique","","## Statut","","Prototype de recherche. Aucune qualification industrielle ni validation expérimentale H-100 n'est revendiquée.","","## Réalisé dans cette version","", "- Outil de fermeture massique conditionnel : aucun débit manquant n'est supposé nul.","- Audit qualité de télémétrie : champs manquants, valeurs numériques invalides, horodatages dupliqués ou désordonnés.","- Propagation Monte Carlo reproductible des incertitudes fournies par l'utilisateur.","- Conservation du couplage thermodynamique réduit et du modèle mécanique HP/LP existants.","","## Limites non levées faute de données","","- Cartes OEM compresseur/turbines et caractéristiques de refroidissement.","- Inerties et lois de couple de démarrage OEM.","- Mesures SCADA H-100 synchronisées.","- Puissances et cartes du compresseur de procédé.","- Validation H-100 indépendante et historique de maintenance/matériaux.","","## Interprétation des jeux publics","","SMART-GTPP et UCI restent des machines distinctes. Leurs résultats servent à vérifier des méthodes sur leurs domaines respectifs, pas à identifier les paramètres H-100.","","## Reproductibilité","","Exécuter `python -m pytest -q -ra` puis `python scripts_run_v764_assurance.py`.","Le JSON associé contient le statut machine et les limites déclarées.",""]
(out/"RAPPORT_ASSURANCE_V764_FR.md").write_text("\n".join(lines),encoding="utf-8")
print(out/"RAPPORT_ASSURANCE_V764_FR.md")
print(out/"assurance_status.json")
