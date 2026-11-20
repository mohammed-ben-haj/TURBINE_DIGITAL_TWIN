# V70.9 — Fiabilisation physique et préparation à la validation industrielle

## Périmètre réellement implémenté

V70.9 reprend V70.8. Le cœur thermodynamique, les équations principales du compresseur/turbine/combustion, le solveur de matching et l'architecture SCADA n'ont pas été remplacés.

### 1. Fermeture des bilans sur plusieurs régimes

- La campagne multi-régimes est versionnée V70.9 et conserve sept consignes synthétiques de 2 à 8 MW.
- Chaque régime exporte la fermeture massique, la fermeture de puissance arbre, le résidu de capacité turbine, les résidus énergétiques combustion/refroidissement, les statuts des cartes et le statut de validation expérimentale.
- Les solutions non convergées ou sur bornes restent signalées. Le solveur n'élargit pas automatiquement ses bornes pour forcer une convergence.
- Les bilans internes sont des tests de cohérence numérique du modèle, pas des preuves de précision machine.

Commande :

```bash
python scripts_run_regime_campaign.py --combustion-mode reduced
```

### 2. Refroidissement intégré au cœur

Trois modes sont disponibles dans `OperatingInputs.cooling_bleed_mode` :

- `fixed_fraction` : ancien mode conservé pour compatibilité, explicitement démonstratif.
- `orifice` : un orifice compressible équivalent, avec Cd, aire effective, pressions et température amont.
- `network` : somme de plusieurs branches d'orifices, chacune avec pressions amont/aval, température amont, Cd et aire effective.

Les débits de purge sont maintenant calculés avant la combustion et réinjectés dans le bilan massique du cœur. En mode `orifice`, la perte de charge amont agrégée est retranchée de la pression de prélèvement compresseur ; la pression aval est la pression réelle de la station de mélange turbine (P3). En mode `network`, chaque branche fournit directement ses deux pressions mesurées. Les températures des branches sont combinées par enthalpie massique pour obtenir une température équivalente de l'air de refroidissement. Le mélange avec les gaz chauds conserve l'audit d'enthalpie.

Activation d'un réseau multi-branche dans un script :

```python
from core.engineering_model import V70EngineeringModel, OperatingInputs

branches = (
    {
        "branch_id": "cooling_stage_1",
        "upstream_pressure_pa": 1.22e6,
        "downstream_pressure_pa": 1.19e6,
        "upstream_temperature_k": 500.0,
        "discharge_coefficient": 0.80,
        "area_m2": 2.0e-5,
    },
    {
        "branch_id": "cooling_stage_2",
        "upstream_pressure_pa": 1.21e6,
        "downstream_pressure_pa": 1.19e6,
        "upstream_temperature_k": 520.0,
        "discharge_coefficient": 0.78,
        "area_m2": 1.5e-5,
    },
)
model = V70EngineeringModel(combustion_mode="reduced")
result = model.run(OperatingInputs(cooling_bleed_mode="network",
                                   cooling_branches=branches))
```

Les nombres ci-dessus sont des exemples de syntaxe uniquement, pas des données constructeur. Ne pas activer le mode réseau avec des dimensions ou coefficients supposés. Les pertes de charge distribuées, labyrinthes, transferts thermiques aube/gaz, refroidissement par film et réinjection à plusieurs stations axiales ne sont pas modélisés : le réseau équivalent ne constitue pas encore un modèle complet de refroidissement d'aubes.

### 3. Validation SCADA indépendante

Un validateur de CSV horodatés est fourni :

```bash
python scripts_validate_scada.py scada_train.csv scada_holdout.csv \
  --combustion-mode reduced --output scada_holdout_report.json
```

Le validateur :
- exige des timestamps ISO-8601 avec fuseau, strictement croissants et uniques ;
- contrôle les entrées numériques et les canaux mesurés ;
- rejette les fichiers train/holdout identiques ou les enregistrements numériques qui se recouvrent ;
- calcule biais, MAE, RMSE, erreur absolue maximale et RMSE rapportée à la moyenne mesurée ;
- ne calibre jamais sur le holdout et indique explicitement que les seuils d'acceptation doivent être définis par l'ingénierie/OEM.

Colonnes d'entrée obligatoires : `ambient_temperature_k`, `ambient_pressure_pa`, `air_flow_kg_s`, `fuel_flow_kg_s`, `shaft_speed_rpm`, `electrical_load_w`, `timestamp_utc`.

Canaux mesurés facultatifs : `measured_turbine_power_w`, `measured_compressor_power_w`, `measured_exhaust_temperature_k`, `measured_turbine_inlet_temperature_k`, `measured_shaft_speed_rpm`, `measured_cooling_bleed_flow_kg_s`, `measured_turbine_mass_flow_kg_s`, `measured_compressor_outlet_temperature_k`, `measured_compressor_outlet_pressure_pa`, `measured_turbine_inlet_pressure_pa`, `measured_turbine_outlet_pressure_pa`, `measured_electrical_available_w`, `measured_net_shaft_power_w`. Le train et le holdout doivent contenir les mêmes canaux mesurés. Voir `calibration/templates/scada_validation_template.csv`.

Le validateur effectue une comparaison modèle/mesures ; il ne remplace pas la calibration spécifique de Stodola et des cartes, pour laquelle les outils dédiés V70 restent nécessaires.

## Résultats de vérification V70.9

- Les tests unitaires couvrent le calcul d'orifice intégré, le réseau multi-branche, la fermeture massique, la température équivalente de refroidissement, les contrôles SCADA et la séparation train/holdout.
- La campagne synthétique n'est pas une campagne d'essais sur turbine.
- En l'absence de fichiers SCADA/OEM fournis, aucune calibration machine et aucune validation expérimentale ne peuvent être déclarées.
- Le mode Cantera doit être réexécuté dans un environnement où Cantera est installé.

## Limites industrielles qui demeurent

- Orifices idéalisés : pas de réseau de refroidissement détaillé, pas de transfert thermique aube/carter, pas de réinjection multi-station.
- Cartes et référence Stodola par défaut : démonstratives tant que les fichiers OEM/essais ne sont pas fournis.
- Arbre : modèle rigide 0D, sans dynamique latérale/torsionnelle ni modèle de paliers.
- Thermique, durée de vie et EnKF : modules encore non couplés à un état dynamique commun.
- Combustion Cantera : calcul coûteux et non qualifié temps réel ; CO/NOx nécessitent validation expérimentale.
- Aucun statut SIL, aucune fonction de protection et aucune commande de turbine réelle ne sont revendiqués.
