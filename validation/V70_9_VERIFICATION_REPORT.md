# V70.9 — Rapport de vérification

## Vérification logicielle

- `python -m compileall -q .` : PASS.
- `pytest -q` : **68 passed, 1 skipped** (69 tests collectés).
- Test Cantera ignoré : Cantera n'est pas installé dans l'environnement d'exécution.
- CLI réduit avec solveur couplé : JSON valide ; matching déclaré convergé sur le point nominal de démonstration ; bilans massique et arbre `INTERNAL_CONSISTENCY_PASS`.
- CLI de validation SCADA : exécuté avec des CSV synthétiques temporaires pour vérifier le parcours complet, les métriques et la provenance. Ces chiffres ne sont pas des résultats de validation de turbine et ne sont pas inclus comme preuve de précision.

## Campagne multi-régimes (modèle réduit synthétique)

- 7 consignes entre 2 et 8 MW.
- 5/7 solutions de matching acceptées ; 2/7 régimes bas/partiel non convergés dans les bornes configurées.
- 0 erreur d'exécution.
- Les 7 cas ferment les audits massique et puissance arbre internes.
- Les 7 cas indiquent une fermeture énergétique interne `INTERNAL_CONSISTENCY_PASS` dans le modèle réduit.
- Le rapport détaillé est `validation/regime_campaign_report.json`.

Cette campagne est un balayage synthétique du modèle. Les 2 cas non convergés sont conservés comme tels et ne sont pas maquillés en succès. La fermeture interne ne signifie pas que les performances prédites correspondent à une machine réelle.

## Refroidissement intégré

- Le mode fixe V70.8 reste le défaut de compatibilité et demeure explicitement démonstratif.
- Le mode `orifice` calcule un débit gouverné par les pressions, la température amont, Cd et l'aire.
- Le mode `network` additionne plusieurs branches et calcule une température équivalente par conservation d'enthalpie de l'air de purge.
- Les tests vérifient la fermeture massique, les régimes étranglé/sous-critique, le rejet d'un débit excessif et l'intégration dans le cœur.
- Aucun coefficient Cd, aire, pression de prise ou température de branche n'a été identifié sur une vraie turbine. Le mode réseau ne doit être activé qu'avec des données constructeur/mesures.

## Validation machine

- Le pipeline SCADA contrôle les timestamps, les colonnes, les valeurs finies, les doublons/recouvrements train-holdout et produit biais, MAE, RMSE et erreur maximale par canal.
- Aucun fichier SCADA ou constructeur de l'utilisateur n'était disponible pour cette exécution.
- **Calibration machine effectuée : aucune. Validation expérimentale : non effectuée.**
- Les limites d'acceptation doivent être définies par l'OEM ou l'équipe d'ingénierie avant examen du holdout.

## Limites toujours ouvertes

- Le réseau de refroidissement est une représentation par restrictions équivalentes ; il ne résout pas les pertes distribuées complexes, le transfert thermique des aubes, le refroidissement par film ou les réinjections multi-stations dans la turbine.
- Les cartes compresseur/turbine et Stodola par défaut restent démonstratives.
- La dynamique arbre/paliers reste 0D rigide.
- Les modèles thermique, durée de vie et EnKF restent non couplés à un ODE global.
- Le calcul Cantera n'a pas été exécuté ici ; pas de qualification temps réel.
- Aucun statut SIL ou aptitude au pilotage/protection d'une turbine réelle n'est revendiqué.
