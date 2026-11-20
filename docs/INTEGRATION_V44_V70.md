# Journal d'intégration sélective V44 → V70 Engineering Clean

| Fonction V44 retenue | Destination | Motif |
|---|---|---|
| `physics/thermodynamics.py` | `physics/` | Cp(T), enthalpie, entropie et inversions |
| `physics/compressor.py` | `physics/` | Calcul de compression et puissance |
| `physics/turbine.py` | `physics/` | Détente et puissance turbine |
| `physics/cooling_bleed.py` | `physics/` | Fermeture du bilan massique de prélèvement |
| `physics/mechanical_shaft.py` | `physics/` | Couple et dynamique de vitesse |
| `physics/thermal_network.py` | `physics/` | Modèle thermique concentré disponible, paramètres à identifier |
| `diagnostics/life_consumption.py` | `diagnostics/` | Accumulation de dommage et estimation RUL indicative |
| `diagnostics/monitoring.py` | `diagnostics/` | Surveillance des marges et indicateurs de tendance |
| `diagnostics/anomaly_detection.py` | `diagnostics/` | Alertes thermiques de base |
| `validation/balances.py` | `validation/` | Auditeur de bilan pour futurs cas intégrés |

## Non retenu

Le moteur V44 complet, l'application Streamlit, les connecteurs SCADA, la visualisation 3D, le ML, les campagnes de données historiques et les anciens tests multi-version n'ont pas été copiés. Ils ne sont pas nécessaires au périmètre demandé et doivent faire l'objet d'un lot distinct si l'utilisateur le souhaite.

## Corrections V70

- Le modèle CRN est renommé `ReducedOrderCRNEngine` : aucun appel Cantera/GRI-3.0 n'est effectué.
- L'EnKF utilise un générateur aléatoire local, contrôle les mesures et borne les états estimés.
- Le module FMEA n'annonce plus une certification SIL; l'import `Tuple` manquant est corrigé et les actions sont nommées comme demandes de protection logicielles.
- Le module de cartes synthétiques présenté comme OEM est exclu du noyau.
- Un orchestrateur de point de fonctionnement connecte compresseur, prélèvement, combustion, turbine, arbre et diagnostics. Il publie le résidu de capacité turbine sans prétendre fermer le matching global.
