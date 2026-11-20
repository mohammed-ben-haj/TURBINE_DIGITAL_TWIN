# Résumé de campagne — données publiques

## Résultats effectivement calculés

### SMART-GTPP
- Données : 7 893 lignes brutes ; 7 doublons exacts retirés ; 7 886 utilisées.
- Modèle sélectionné par CV sur le train : ExtraTrees.
- Validation croisée train 3-fold : RMSE moyen 1.1463 (unité de EP telle que publiée dans le CSV).
- Holdout aléatoire indépendant : 1 972 lignes ; MAE 0.7943 ; RMSE 1.0631 ; R² 0.9710.
- Baseline moyenne : RMSE 6.2441.
- Statut : benchmark de prédiction EP spécifique à SMART-GTPP, pas calibration thermodynamique H-100.

### UCI Micro Gas Turbine
- 52 940 observations de train issues des expériences 1, 9, 20, 21, 23 et 24.
- 18 285 observations de test issues des expériences 4 et 22, gardées hors calibration.
- Modèle identifié : FOPDT avec gain statique quadratique.
- Paramètres : P(3 V)=1 107.67 W ; gain linéaire 292.28 W/V ; gain quadratique 0.478 W/V² ; tau=143.05 s ; retard=27.90 s (borne imposée 30 s).
- Train : MAE 125.67 W ; RMSE 171.45 W ; R² 0.9438.
- Test : MAE 224.55 W ; RMSE 322.33 W ; R² 0.8411.
- Test expérience 4 : RMSE 174.39 W ; R² 0.9548.
- Test expérience 22 : RMSE 434.38 W ; R² 0.7015.
- Statut : identification entrée-sortie d'une microturbine 3 kW ; robustesse inter-expériences insuffisante pour un usage fiable.

### Ban Shan
- L'étude décrit 288 039 enregistrements de la GE 9FA de Hangzhou Ban Shan (juin 2019–juin 2021).
- Les fichiers bruts n'ont pas été obtenus : aucune calibration Ban Shan n'est déclarée.
- Machine distincte de la H-100.

## Interprétation générale

Cette campagne prouve que les outils de benchmark et d'identification fonctionnent sur deux jeux publics réels. Elle ne calibre pas les paramètres H-100 : ni rendement compresseur/turbine, ni débit d'air/carburant, ni inerties, ni couples HP/LP, ni lois de commande. Le passage à la calibration H-100 nécessite des mesures H-100 avec dictionnaire de tags, unités, incertitudes et holdout indépendant.
