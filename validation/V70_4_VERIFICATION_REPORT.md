# Rapport de vérification V70.4

## Modifications vérifiées

- Audit masse/arbre intégré à chaque calcul de fonctionnement.
- Le bilan arbre utilise une variation discrète d'énergie cinétique calculée depuis la vitesse avant/après intégration.
- Résidus énergétiques compresseur/chambre/turbine séparés en mode thermodynamique réduit.
- Pas de mélange des corrélations cp réduites avec les propriétés de mélange Cantera.
- Validation Stodola train/holdout déterministe ; aucun point holdout n'est utilisé pour ajuster le coefficient.
- Métadonnées `unknowns` corrigées en `air_flow_kg_s` et `shaft_speed_rpm`.

## Vérification logicielle

- `python -m compileall -q .` : réussi.
- `python -m pytest -q -rA` : **30 réussis, 0 échoué, 1 ignoré**.
- Test ignoré : smoke test Cantera, car Cantera n'est pas installé dans l'environnement de construction.
- Démonstration reduced + matching : fermeture numérique du débit et de l'arbre ; voir `demo_v70_4_reduced_matching.json`.

## Résultats de démonstration

- Débit d'air apparié : environ 20.0221 kg/s.
- Vitesse arbre appariée : environ 7835.8 rpm.
- Résidu relatif capacité turbine : environ 1.0e-13.
- Résidu relatif puissance arbre : environ 7.1e-13.
- Audit masse : PASS.
- Audit arbre : PASS.

Ces résultats démontrent uniquement la fermeture mathématique du modèle réduit sur ses propres paramètres. Ils ne valident pas une turbine réelle.

## Limitations non levées

- Aucun jeu OEM/mesures de terrain n'a été fourni ; aucune calibration réelle n'est donc déclarée.
- Les cartes par défaut, le point Stodola de référence et les paramètres matériau restent illustratifs.
- Le calcul énergie Cantera n'a pas été exécuté faute de dépendance disponible.
- La ligne de pompage compresseur reste indisponible sans données mesurées.
- Pas de validation expérimentale, de qualification industrielle, ni de certification SIL.
