# V7.5 — évolutions d'ingénierie et limites de qualification

## Périmètre

V7.5 étend la base logicielle 7.4.0 sans remplacer le solveur thermodynamique,
les composants, le chemin SCADA ou le frontend 3D. Le fichier HTML 3D est
conservé byte pour byte. Les identifiants historiques des classes internes sont
conservés pour compatibilité.

## Modifications livrées

1. **Bilans de premier principe par composant** — `validation/component_energy_balances.py`
   calcule explicitement les bilans compresseur, chambre de combustion et turbine
   à partir de débits, enthalpies spécifiques, puissance d'arbre, LHV et pertes
   thermiques déclarées. Les résidus sont exposés sans seuil universel arbitraire.
   `validation/balances.py` reste disponible pour les audits intégrés antérieurs.
2. **Identification Gas Path** — `identification/gas_path_analysis.py` estime
   les rendements isentropiques compresseur/turbine et la récupération de pression
   de combustion à partir de températures et pressions absolues synchronisées.
   Les corrélations Cp(T) réduites du projet sont utilisées. L'analyse refuse les
   données hors domaine et signale les limites d'observabilité. Elle ne remplace
   pas un GPA industriel complet.
3. **Estimation LHV** — `physics/fuel_properties.py` calcule un LHV de mélange
   gazeux par pondération massique à partir d'une composition molaire déclarée.
   Ce n'est pas une mesure calorimétrique et aucune composition n'est déduite
   automatiquement de la puissance. Les fractions doivent sommer à 1.
4. **Cartes compresseur adaptatives** — `calibration.map_calibration.py` propose
   `AdaptiveCompressorMap` : choix entre interpolation linéaire Delaunay et
   Clough–Tocher sur erreur leave-one-out. Aucune donnée synthétique n'est créée,
   aucune extrapolation hors enveloppe convexe n'est autorisée. Activation via
   `V70EngineeringModel(..., compressor_map_method="adaptive")` avec un CSV OEM
   ou d'essais qualifié. La méthode linéaire reste le défaut de compatibilité.
5. **Validation multivariée** — `validation/multivariate_validation.py` calcule
   MAE, RMSE, biais, erreur maximale, résidus standardisés, chi-deux réduit et
   couvertures 1σ/1,96σ lorsque les incertitudes combinées sont fournies.
6. **Dégradation thermomécanique** — `materials/thermomechanical_history.py`
   accumule des dommages de fluage et LCF par blocs d'historique avec une règle
   de Miner de dépistage. Aucun RUL n'est déclaré lorsque les paramètres creep
   et LCF ne sont pas tous deux calibrés. L'interaction creep-fatigue et les
   contraintes multiaxiales ne sont pas résolues.
7. **Correction ML contrainte** — `ml/physics_constrained_residual.py` entraîne
   une régression Ridge sur des résidus, exige des fichiers train/holdout
   distincts et non chevauchants, borne la correction et permet un validateur
   physique de rejeter la correction. Le prédicteur physique reste primaire.

## Données attendues

- GPA : `templates/experimental_data/gas_path_station_measurements_template.csv`.
  Pressions absolues en Pa, températures en K, stations cohérentes et données
  synchronisées. Au moins cinq points sont exigés.
- Cartes : les quatre colonnes de `calibration/templates/compressor_map_template.csv`,
  renseignées par des mesures/OEM et avec couverture 2D.
- LHV : composition gazeuse molaire déclarée, ou mesure calorimétrique certifiée.
- Validation : paires mesuré/prédit et incertitude combinée documentée.
- Dégradation : historique de température métal, contrainte, déformation/cycles,
  plus données d'essais pour l'alliage et le composant réels.
- ML : résidus calculés contre mesures indépendantes; les jeux train et holdout
  doivent être distincts, non identiques et sans enregistrements en chevauchement.

## Exécution

```bash
python -m compileall -q .
python -m pytest -ra
python scripts_v75_gas_path_analysis.py measurements.csv --output gas_path_v75.json
```

Exemple d'activation d'une carte adaptative :

```python
from core.engineering_model import V70EngineeringModel
model = V70EngineeringModel(compressor_map_csv="compressor_oem.csv",
                            compressor_map_method="adaptive")
```

## Statut scientifique

Le code et les tests démontrent le fonctionnement logiciel des méthodes sur des
cas synthétiques/contrôlés. Ils ne démontrent pas que les paramètres de la
machine réelle sont identifiés, que la carte adaptative est meilleure sur une
machine OEM, que le LHV correspond à un échantillon réel, ni que la durée de vie
est prédite avec justesse. Les bases SMART-GTPP et microturbine ne contiennent
pas toutes les stations thermodynamiques et historiques matériaux nécessaires
pour valider simultanément ces fonctions.

Les références de veille (Huang et al. 2025; Farhat & Altarawneh 2025; IEEE ETFA
2026; ASME VVUQ) motivent les familles de méthodes. Le code livré est une
implémentation d'ingénierie propre au projet, pas une reproduction certifiée de
ces publications ni une déclaration de conformité à un standard.
