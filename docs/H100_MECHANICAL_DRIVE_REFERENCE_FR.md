# Référence H-100 — entraînement mécanique

Cette documentation décrit la branche H-100 à deux arbres HP/LP intégrée au jumeau numérique. Elle s’appuie sur les valeurs explicitement publiées dans la brochure Mitsubishi Power H-100 Mechanical Drive fournie au projet. Les données non publiées ne sont pas inférées.

## Architecture et référence

Le registre de référence est `config/h100_reference.json` et le registre de provenance est `config/h100_parameter_register.json`. Les valeurs nominales de vitesse, puissance et architecture sont séparées des paramètres manquants : inerties HP/LP, cartes compresseur/turbines, carte du compresseur procédé, calendrier combustible, lois de commande et mesures de stations.

## Couplage thermodynamique-mécanique

`h100/thermodynamic_coupling.py` calcule les puissances de composants à partir des débits massiques et des différences d’enthalpie aux stations, puis convertit ces puissances en couples via `T = P/ω`. Le couplage exige des vitesses HP/LP non nulles ; le démarrage n’est pas modélisé faute de cartes couple-vitesse OEM.

Les propriétés `Cp(T)` sont des corrélations génériques et non une calibration H-100. Les débits et températures doivent être mesurés ou provenir d’un modèle identifié, avec une provenance explicite. Les bilans de débit optionnels sont calculés uniquement lorsque les flux nécessaires sont fournis ; une donnée absente reste `NOT_EVALUATED` et n’est jamais assimilée à zéro.

## Ingestion SCADA et télémétrie

`h100/scada_adapter.py` lit les colonnes décrites dans `templates/h100/h100_scada_measurements_template.csv`. Les inerties et les conditions initiales des deux rotors sont des entrées utilisateur. Le JSON exporté est servi en lecture seule par `serve_h100_3d.py`.

## Courbes de performance

Les points de `data/public/MHI_H100/h100_lp_performance_curves_digitized.csv` sont relevés manuellement à partir de graphiques publiés à 15 °C. Ce sont des numérisations approximatives, non des tableaux OEM ; leur incertitude de numérisation n’est pas fournie. Aucune correction environnementale n’est appliquée sans une surface de correction OEM explicite.

## Limites

Aucune mesure SCADA H-100 synchronisée ni jeu de holdout H-100 indépendant n’est inclus. Les cartes OEM, les inerties, la dynamique de démarrage, les lois de contrôle et les données de maintenance restent nécessaires pour une validation expérimentale. Le code est un prototype d’ingénierie en lecture seule, pas un contrôleur ni un système certifié.
