# V70.3 — rapport de vérification technique

## Résultat logiciel

- `python -m compileall -q .` : réussi.
- `python -m pytest -q -rA` : **25 réussis, 0 échec, 1 ignoré**.
- Le test ignoré est le smoke test Cantera : Cantera n'est pas installé dans l'environnement de construction.
- `python main.py --combustion-mode reduced --solve-matching` : exécution réussie.

## Matching couplé — démonstrateur réduit uniquement

Le solveur V70.2 (un seul résidu de débit) est remplacé par un ajustement non linéaire borné avec deux inconnues indépendantes : débit d'air et vitesse d'arbre. Le rapport air/combustible et la charge électrique sont maintenus fixes. À chaque itération, la pression compresseur, la pression d'expansion et les rendements sont recalculés à partir des modèles ou des cartes chargées. Les deux résidus imposés sont :

1. capacité de passage turbine / débit gaz ;
2. bilan de puissance de l'arbre, accessoires compris.

Sur les paramètres de démonstration et en mode combustion réduit :

- débit d'air ajusté : **20,0221 kg/s** ;
- débit combustible ajusté : **0,43798 kg/s** (rapport air/combustible conservé) ;
- vitesse d'arbre calculée : **7835,8 tr/min**, alors que l'initialisation était 9800 tr/min ;
- résidu capacité : environ **2,1e-12 kg/s** ;
- résidu puissance arbre : environ **3,5e-6 W** ;
- convergence obtenue en **9 évaluations**.

**Interprétation :** le point initial à 9800 tr/min n'était pas à l'équilibre dans le modèle réduit. Le solveur trouve un point d'équilibre mathématique dans les bornes imposées. Cela ne valide ni la constante Stodola initiale, ni les cartes analytiques, ni les caractéristiques de la turbine réelle. Les valeurs calculées ne sont pas des consignes opérationnelles.

## Calibration maintenant disponible

- Fit multi-points du coefficient Stodola depuis un CSV indépendant.
- Chargement de cartes compresseur et rendement turbine depuis CSV ; interpolation hors enveloppe refusée.
- Ajustement Larson-Miller, Manson-Coffin et Paris à partir de CSV d'essais matériaux.
- Bilans élémentaires C/H/O/N ajoutés à la sortie Cantera.
- Script de sensibilité PFR 8/16/32/64 cellules.

Les fichiers de calibration réels n'ont pas été fournis avec V70.2. Par conséquent, **aucune calibration constructeur ou matériau réelle n'a été effectuée** dans cette livraison. Les CSV modèles sont vides et ne contiennent pas de valeurs inventées.

## Cantera

Cantera n'est pas installé ici ; son solveur WSR/PFR et la nouvelle vérification C/H/O/N n'ont donc pas été exécutés. Le code est syntaxiquement compilé, mais son runtime demeure à vérifier dans un environnement où `cantera>=3.0` et `gri30.yaml` sont disponibles. La cascade CSTR reste une approximation CRN, pas une CFD.

## Limites industrielles restantes

- Les cartes restent illustratives jusqu'à chargement des cartes OEM ou essais.
- La capacité Stodola reste démonstrative tant que les points multi-régimes indépendants ne sont pas fournis.
- Les coefficients matériaux restent illustratifs tant que les essais propres à l'alliage, au traitement et à l'orientation ne sont pas fournis.
- Aucun essai de validation sur turbine réelle, qualification SIL, qualification cybersécurité OT ou autorisation de commande industrielle n'est revendiqué.
