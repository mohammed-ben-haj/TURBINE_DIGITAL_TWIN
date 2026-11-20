# V7.7 — Rapport de calibration avec les données disponibles

## Périmètre et règle de provenance
Cette campagne utilise SMART-GTPP, UCI Micro Gas Turbine et les références nominales H-100 déjà enregistrées. SMART-GTPP et UCI sont des machines distinctes de la H-100. Aucun coefficient, rendement, poids ML, inertie ou constante de temps issu de ces jeux n'est transféré à la H-100.

## 1. Préparation des données
- SMART-GTPP : 7893 lignes brutes, 7 doublons exacts, 0 cellules manquantes. Pas d'horodatage; unités et définitions de tags non entièrement vérifiées.
- UCI : 71225 lignes, 52940 train, 18285 test; temps contrôlé par expérience. Les expériences officielles test sont conservées hors ajustement.
- Les régimes SMART ci-dessous sont des quartiles de la sortie EP pour analyser les erreurs, pas des états physiques certifiés.

## 2. Calibration thermodynamique
**Non réalisée pour H-100.** Les rendements compresseur/HP/LP, cartes, débit d'air, débit combustible, refroidissement et pertes combustor ne sont pas identifiables sans mesures de stations et données OEM détaillées. Les propriétés Cp(T) génériques restent des approximations, pas des coefficients calibrés.

## 3. Calibration énergétique
- SMART-GTPP : modèle sélectionné ExtraTrees; holdout aléatoire MAE=0.7943, RMSE=1.0631, R²=0.9710. Unité EP non confirmée par dictionnaire complet.
- Ce résultat calibre un surrogate statistique EP propre au jeu SMART-GTPP; il ne donne pas les puissances internes compresseur/HP/LP ni le rendement thermique H-100.
- Bootstrap IID à 95 % sur le holdout : MAE [0,764 ; 0,829], RMSE [1,016 ; 1,116], R² [0,9673 ; 0,9741]. Ces bornes sont conditionnelles à l'hypothèse IID et ne couvrent pas l'incertitude de campagne.
- Analyse descriptive par quartile de EP mesurée : RMSE respectives 1,196 ; 1,094 ; 0,959 ; 0,986. Il n'y a pas de dérive monotone évidente de l'erreur avec ces quartiles, mais cela ne remplace pas une validation par régime physique.
- Importance par permutation (non causale) : AT et CPD sont les variables les plus informatives dans ce benchmark, suivies de TTXM et GP. Les unités et définitions de tags doivent être confirmées avant interprétation physique.

## 4. Calibration mécanique
- Couple nominal LP côté arbre de sortie calculé par T=P/ω à partir de la puissance et vitesse nominales publiées. C'est un point de référence dérivé, pas une mesure ni un ajustement d'inertie.
- 60HZ_3600RPM: 285.55 kN·m à 3600 rpm (P=107650 kW).
- 50HZ_3000RPM: 381.65 kN·m à 3000 rpm (P=119900 kW).
- Inerties HP/LP, couples internes, couple compresseur procédé et accélérations transitoires restent non identifiés.

## 5. Calibration dynamique
- UCI : FOPDT empirique tension de commande → puissance électrique. Paramètres: P(3V)=1107.67 W, gain linéaire=292.28 W/V, gain quadratique=0.4779 W/V², tau=143.05 s, retard=27.90 s.
- Holdout officiel (expériences 4 et 22): MAE=224.55 W, RMSE=322.33 W, R²=0.8411.
- Détail par expérience : ex. 4, RMSE 174,39 W / R² 0,9548; ex. 22, RMSE 434,38 W / R² 0,7015. Le modèle statique quadratique est meilleur que le FOPDT sur l'expérience 22 (RMSE 207,63 W contre 434,38 W), alors que le FOPDT est nettement meilleur sur l'expérience 4 (174,39 W contre 468,16 W).
- L'écart marqué entre expériences montre une robustesse inter-expériences limitée. Ce modèle ne représente pas les dynamiques HP/LP H-100.

## 6. Validation indépendante et incertitudes
- UCI : expériences 4 et 22 non utilisées pour l'ajustement; métriques calculées séparément et globalement.
- SMART : holdout IID aléatoire et bootstrap IID des métriques; l'absence d'horodatage empêche une validation chronologique.
- Les intervalles bootstrap ne sont pas des intervalles de confiance de campagne ni des incertitudes de capteur. Aucun intervalle H-100 n'est déclaré sans incertitudes sources.

## Décision technique
V7.7 apporte une campagne reproductible et des résultats quantifiés sur les données réellement disponibles. Le statut reste PARTIAL_CALIBRATION. Une calibration thermodynamique et dynamique H-100 exige des tags SCADA synchronisés, des unités, des incertitudes, des cartes OEM et un holdout H-100 indépendant.

## Reproduction
```bash
python scripts_run_v77_calibration.py
python -m pytest -q -ra
```
