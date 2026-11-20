# Statut de calibration — V70.5

| Domaine | Méthode disponible | Données réelles fournies | Statut réel |
|---|---|---:|---|
| Combustion réduite | Bilan enthalpique variable Cp(T) | Non | Fermeture interne améliorée ; modèle non calibré |
| Combustion Cantera | Bilan enthalpique Cantera + bilans élémentaires | Non | Code disponible, runtime non exécuté ici (Cantera absent) |
| Compresseur | Carte CSV 2D + holdout externe | Non | Carte analytique illustrative ; pompage indisponible |
| Turbine | Stodola multi-points + carte rendement 3D + holdout externe | Non | Référence et rendement illustratifs |
| Arbre | Intégration énergétique discrète | Non | Cohérence numérique vérifiée, inertie non identifiée sur machine |
| Refroidissement | Conservation masse/enthalpie | Non | Cohérence interne vérifiée, taux de prélèvement non identifié |
| Fluage / LCF / fissuration | Ajustements sur essais dédiés | Non | Paramètres illustratifs |

**Calibration réelle effectuée : aucune.** Les gabarits CSV restent vides. Une calibration n'est considérée comme réalisée qu'avec des données OEM/essais traçables, un fichier d'identification, un holdout indépendant et des critères d'acceptation préétablis.


## Mise à jour V70.9

Le modèle dispose désormais d'un mode de purge par orifice équivalent et d'un mode réseau multi-branche intégrés au cœur massique/enthalpique. Le mode par défaut reste `fixed_fraction` tant que Cd, sections efficaces et pressions/températures de chaque branche ne sont pas issus de mesures ou de données OEM.

Un pipeline `scripts_validate_scada.py` compare les sorties à un holdout SCADA horodaté indépendant et calcule biais/MAE/RMSE/erreur maximale. Aucun CSV SCADA ou OEM machine n'a été fourni pour cette livraison : calibration réelle et validation expérimentale restent donc **non effectuées**.
