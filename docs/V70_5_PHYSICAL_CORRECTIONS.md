# V70.5 — Corrections physiques et campagne de validation

## Périmètre

V70.5 conserve le cœur V70. Les modifications portent exclusivement sur les équations physiques, les domaines de validité, les bilans et les protocoles de calibration/validation.

## 1. Combustion

### Mode réduit

- La baisse arbitraire de 180 K à la sortie du PFR a été supprimée : aucune perte thermique ni injection distribuée n'était résolue dans ce modèle réduit.
- La température de sortie est calculée par inversion de l'enthalpie avec les corrélations Cp(T) du même modèle :

  `m_air h_air(T2) + m_fuel LHV = (m_air + m_fuel) h_gas(T_ad)`.

- Le mode réduit rejette `phi > 1`, car il ne modélise ni combustible imbrûlé ni produits de combustion riches.
- Le combustible est supposé entrer à l'état de référence d'enthalpie sensible nulle. Cette hypothèse est documentée et doit être remplacée si la température réelle du combustible est connue.
- Le modèle reste un estimateur réduit, sans validation cinétique ou émissions.

### Mode Cantera

Le bilan du WSR + cascade CSTR/PFR est calculé avec les enthalpies massiques Cantera des réactifs et produits. Ces enthalpies incluent les enthalpies de formation : il ne faut donc pas ajouter une seconde fois le PCI. Le bilan est :

`m_dot_WSR h_fresh + m_dot_dilution h_air = m_dot_out h_products`.

Le bilan suppose un CRN adiabatique ; les pertes de paroi ne sont pas identifiées. Le calcul n'a pas été exécuté dans l'environnement de construction si Cantera y est absent.

## 2. Compresseur et turbine

- Les coordonnées hors domaine de la carte analytique illustrative du compresseur sont maintenant rejetées au lieu d'être écrêtées.
- Les facteurs de dégradation hors `(0,1]` sont rejetés ; aucune correction silencieuse.
- Les cartes CSV exigent des points uniques et un domaine de rang suffisant (2D compresseur, 3D turbine), ainsi que des rendements physiques et rapports de pression supérieurs à 1.
- Les points hors enveloppe convexe sont rejetés. La ligne de pompage n'est pas inventée ; la marge reste `UNAVAILABLE` sans ligne mesurée.
- Les états Stodola doivent être finis et positifs.

## 3. Arbre et refroidissement

- L'intégration de l'arbre utilise la conservation de l'énergie cinétique pour puissance nette constante pendant un pas :

  `omega_next² = omega² + 2 P_net dt / J`.

- La variation discrète `J/2 (omega_next² - omega²)/dt` est auditée indépendamment contre la puissance nette.
- Le mélange de refroidissement conserve explicitement masse et enthalpie ; les résidus sont exposés en sortie de simulation.
- Si la puissance nette négative ferait traverser la vitesse zéro pendant un pas, la vitesse est bornée à l'arrêt et le résidu signale le déficit non représenté. Aucun modèle de démarreur ou de redémarrage n'est inventé.

## 4. Campagne multi-régimes et calibration

Commande de campagne numérique :

```bash
python scripts_run_regime_campaign.py --combustion-mode reduced
```

Elle couvre sept consignes synthétiques de 2 à 8 MW, en résolution couplée débit/vitesse. Le rapport distingue les fermetures convergées des régimes où le solveur ne trouve pas de solution dans ses bornes. Ces points ne sont pas des mesures de turbine.

Calibration Stodola sur train + holdout externe :

```bash
python scripts_calibrate_stodola.py mesures_train.csv --holdout-csv mesures_holdout.csv
```

Validation de cartes :

```bash
python scripts_validate_map_holdout.py compressor carte_train.csv carte_holdout.csv
python scripts_validate_map_holdout.py turbine carte_train.csv carte_holdout.csv
```

Le fichier holdout n'est jamais utilisé pour ajuster le modèle. Les métriques ne valent acceptation que si elles sont comparées à des critères fixés à l'avance et aux incertitudes instrumentales. Les cartes et paramètres matériau restent non calibrés sans données OEM/essais traçables.

## Résultats de la construction

- Test suite : 42 réussis, 0 échec, 1 ignoré (Cantera non installé).
- Compilation Python : réussie.
- Campagne synthétique : 7 régimes, 5 fermetures couplées convergées, 2 régimes bas sans fermeture acceptable, 0 erreur d'exécution. Les deux échecs atteignent au moins une borne de recherche ; ces bornes sont numériques, pas des limites OEM.
- Cas nominal réduit : résidu combustion 0.0001695 %, résidu mélange refroidissement environ 1.42e-11 %, bilan massique PASS, bilan arbre PASS, audit énergétique interne PASS.

Les résidus quasi nuls démontrent la cohérence des équations codées et des propriétés simplifiées ; ils ne prouvent pas la précision du modèle sur une turbine réelle. Les cartes compresseur/turbine et la référence Stodola restent illustratives, et aucune calibration réelle n'a été effectuée faute de données.
