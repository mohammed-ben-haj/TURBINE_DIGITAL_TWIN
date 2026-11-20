# V70.2 — rapport de vérification

## Résultats logiciels

- `pytest -q` : **18 réussis, 0 échec, 1 ignoré**.
- `python -m compileall -q .` : compilation syntaxique réussie.
- `python main.py --combustion-mode reduced --solve-matching` : exécution réussie.
- Débit d'air trouvé par le solveur réduit : environ **32,0935 kg/s**.
- Débit gaz turbine : environ **32,7955 kg/s**.
- Capacité Stodola au point convergé : environ **32,7955 kg/s**.
- Résidu de matching : inférieur à **1e-10 kg/s**.
- Erreur de bilan massique : **0 %** dans ce calcul.
- Température après mélange du bleed en mode réduit : environ **1393,36 K**, au lieu d'utiliser directement la température PFR chaude.

Ces chiffres proviennent du mode réduit de régression et du point de référence de démonstration. Ils ne sont pas des résultats Cantera et ne constituent pas une validation d'une turbine réelle.

## Cantera / GRI-Mech 3.0

Le code réel a été ajouté dans `physics/combustion_cantera.py`. Il charge `gri30.yaml`, résout un WSR ouvert en régime permanent, un PFR approché par une cascade de CSTR avec injection progressive d'air de dilution, calcule les espèces CO/NO/NO2/O2 sur base sèche, puis mélange le bleed par conservation d'enthalpie avant la détente Cantera.

**Runtime non vérifié dans cet environnement** : l'installation de Cantera a échoué à cause de l'absence d'accès réseau/DNS au dépôt de paquets. Le test vérifie que le programme échoue explicitement si Cantera est absent, sans retomber silencieusement sur les corrélations empiriques. Après `pip install -r requirements.txt`, il faut exécuter `python main.py --combustion-mode cantera` et vérifier convergence des réacteurs, température, composition, résidus d'enthalpie et sensibilité au nombre de cellules PFR.

## Limites de validation physique

1. Le coefficient Stodola est normalisé sur 32,7 kg/s à 1400 K avec les pressions du cas V70. C'est un point de démonstration, pas une mesure OEM.
2. La carte compresseur est toujours analytique illustrative.
3. GRI-Mech 3.0 est utilisé à environ 11,7 atm dans le cas nominal, au-delà de la plage de pression communément citée jusqu'à 10 atm ; une validation spécifique est nécessaire.
4. La cascade CSTR n'est pas un calcul CFD de chambre de combustion.
5. Les coefficients matériaux et l'EnKF restent à identifier avec données physiques.
