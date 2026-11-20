# Rapport de vérification — V70.5

## Résultats logiciels

- `python -m compileall -q .` : PASS.
- `pytest -q -rA` : 42 passed, 0 failed, 1 skipped.
- Test ignoré : exécution de Cantera GRI-Mech, car le paquet Cantera n'est pas installé dans l'environnement.
- CLI `main.py --combustion-mode reduced --solve-matching` : exécuté avec succès.

## Cas nominal réduit avec matching

- Débit d'air calculé : voir `validation/demo_v70_5_reduced_matching.json`.
- Débit combustible calculé à rapport air/combustible constant : voir le même rapport.
- Vitesse calculée : voir le même rapport.
- Les résidus relatifs de capacité et de puissance sont consignés dans le rapport JSON.
- Bilan masse : PASS.
- Bilan arbre : PASS.
- Fermeture énergétique numérique : PASS.
- Résidu combustion réduit : 0.0001695 %.
- Résidu mélange refroidissement : 1.42e-11 %.

## Campagne multi-régimes synthétique

Fichier : `validation/regime_campaign_report.json`.

- 7 régimes synthétiques de 2 à 8 MW.
- 5 fermetures couplées convergées (4, 5, 6, 7 et 8 MW).
- 2 régimes bas (2 et 3 MW) où le solveur ne trouve pas de fermeture acceptable dans les bornes de recherche.
- 2 tentatives non convergées touchent une ou plusieurs bornes numériques ; ces bornes ne sont pas des limites OEM.
- Aucune des 5 solutions convergées n'est bloquée sur une borne de recherche ; le cas nominal est maintenant intérieur au domaine numérique.
- 0 erreur d'exécution.

Ces régimes sont construits à partir des paramètres du modèle, et ne sont pas des points mesurés. Les échecs de matching sont conservés et non maquillés.

## Limites persistantes

- Aucune donnée constructeur ou campagne terrain fournie.
- Cartes compresseur et turbine par défaut toujours analytiques et illustratives.
- Coefficient Stodola par défaut toujours issu d'un point de démonstration.
- Marge au pompage indisponible sans ligne mesurée.
- Paramètres matériaux non calibrés.
- Cantera non exécuté dans cet environnement ; le bilan d'énergie Cantera doit encore être confirmé en runtime.
- Pas de validation expérimentale, certification SIL ou qualification industrielle.

## Interprétation

La fermeture énergétique réduite est désormais cohérente avec les corrélations Cp(T) du modèle et l'artifice de baisse de température PFR a été supprimé. Ce PASS est une fermeture mathématique interne, pas une validation de température de flamme ou de performance d'une vraie turbine.
