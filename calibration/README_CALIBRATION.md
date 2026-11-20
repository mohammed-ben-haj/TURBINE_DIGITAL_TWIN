# V70.5 — protocole de calibration identifiable et validation indépendante

Aucun paramètre OEM ou matériau n'est considéré calibré par défaut. Un ajustement numérique n'est pas accepté comme calibration réelle sans provenance, unités, incertitudes et holdout indépendant.

## Turbine — coefficient Stodola

CSV train requis : `mass_flow_kg_s,t3_k,p3_pa,p4_pa`. Fournir au moins deux points valides (trois ou plus recommandés) avec diversité de régime. Le rapport indique l'étendue des facteurs opératoires ; une plage trop étroite appelle des points supplémentaires.

```bash
python scripts_calibrate_stodola.py mesures_train.csv --holdout-csv mesures_holdout.csv
```

Le coefficient est ajusté uniquement sur `mesures_train.csv`. Le fichier holdout distinct est utilisé uniquement pour RMSE, biais et erreur maximale. Sans holdout, le statut reste `TRAIN_FIT_ONLY_HOLDOUT_NOT_PROVIDED`. Pour des données temporelles corrélées, réserver une campagne/journée/régime complet, plutôt qu'un échantillonnage aléatoire de points voisins.

## Carte compresseur

CSV requis : `corrected_speed_rel,corrected_flow_rel,pressure_ratio,efficiency`. Au moins quatre points uniques non colinéaires couvrant un domaine 2D. La pression doit être supérieure à 1 et le rendement dans (0,1]. Les points hors enveloppe convexe sont rejetés.

```bash
python scripts_validate_map_holdout.py compressor carte_compresseur_train.csv carte_compresseur_holdout.csv
```

La marge de pompage ne peut pas être calculée sans une ligne de pompage mesurée et documentée.

## Carte turbine

CSV requis : `corrected_speed_rel,expansion_pressure_ratio,corrected_flow_rel,efficiency`. Au moins quatre points uniques couvrant un domaine 3D de rang complet. La capacité massique doit en plus être identifiée avec les points Stodola.

```bash
python scripts_validate_map_holdout.py turbine carte_turbine_train.csv carte_turbine_holdout.csv
```

Les points holdout doivent rester dans l'enveloppe du train ; aucun résultat extrapolé n'est produit.

## Matériaux

- Fluage : `stress_mpa,temperature_k,rupture_time_hours` → `fit_larson_miller_csv`.
- Fatigue LCF : `temperature_k,total_strain_range,cycles_to_failure` → `fit_manson_coffin_csv(path, young_modulus_25c_gpa)`.
- Fissuration : `delta_k_mpa_sqrt_m,da_dn_m_per_cycle` → `fit_paris_csv`.

Les données doivent identifier nuance, traitement thermique, orientation, environnement, méthode d'essai et incertitudes. Ne pas transférer les paramètres d'une nuance ou d'une orientation à une autre. Réserver des essais indépendants pour validation.

## Combustion

Exécuter `python scripts_validate_cantera.py` puis `python scripts_cantera_convergence.py` dans un environnement avec Cantera installé. Contrôler bilans C/H/O/N, bilan enthalpique, stabilité de T, NOx et CO entre 8/16/32/64 cellules. La cascade CSTR demeure une approximation CRN et non une CFD.

## Campagne multi-régimes

```bash
python scripts_run_regime_campaign.py --combustion-mode reduced
```

La campagne livrée est synthétique et vérifie la cohérence numérique du modèle sur plusieurs consignes. Elle n'est pas une campagne d'essais machine et ne peut pas servir de données d'identification.

## Règle d'acceptation

Séparer strictement train et holdout. Documenter capteurs, incertitudes, conditions ambiantes, unités, synchronisation, état stabilisé, limites de la machine et critères d'acceptation avant l'ajustement. Archiver les données brutes, versions, paramètres, résidus et jeux de validation. Ne calibrer que les paramètres identifiables avec la quantité et la diversité de données disponibles.
