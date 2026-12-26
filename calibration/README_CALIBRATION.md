# Calibration et validation des paramètres

Un ajustement numérique n’est pas une calibration réelle sans provenance, unités, incertitudes et holdout indépendant.

## Coefficient de Stodola

CSV d’entraînement requis : `mass_flow_kg_s,t3_k,p3_pa,p4_pa`. Utiliser un fichier de holdout indépendant :

```bash
python calibrate_stodola.py mesures_train.csv --holdout-csv mesures_holdout.csv
```

Sans holdout distinct, le résultat demeure un ajustement d’entraînement uniquement.

## Cartes compresseur et turbine

Les points doivent couvrir le domaine mesuré. Les requêtes hors enveloppe sont rejetées ; aucune extrapolation implicite n’est produite.

```bash
python validate_map_holdout.py compressor map_train.csv map_holdout.csv
python validate_map_holdout.py turbine map_train.csv map_holdout.csv
```

## Validation SCADA

Les jeux d’entraînement et de holdout doivent être séparés, horodatés et documentés. Utiliser `validate_scada.py` ou `validate_h100_holdout.py` selon le modèle concerné.

## Calibration matériaux

Les essais de fluage, fatigue et fissuration doivent documenter nuance, traitement thermique, orientation, environnement, méthode d’essai et incertitudes. Les paramètres ne sont pas transférables d’un matériau ou d’une orientation à une autre.

## Combustion

Lancer `python validate_cantera.py` et `python check_cantera_convergence.py` dans un environnement avec Cantera. La cascade CRN/CSTR reste une approximation de réseau de réacteurs, pas une CFD.

## Campagne multi-régimes

```bash
python run_regime_campaign.py --combustion-mode reduced
```

Cette campagne est un balayage numérique synthétique ; elle ne remplace pas des essais de la machine.
