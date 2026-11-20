# V7.6.4 — État des cinq phases d'assurance

## Phase 1 — Fiabilisation physique

**État : améliorations de diagnostic livrées, validation complète non démontrable.**
- Le modèle thermodynamique Cp(T), le couplage enthalpique et les deux équations de rotor sont conservés.
- Le couplage expose désormais une fermeture massique conditionnelle entre air/combustible/soutirage et entre HP/refroidissement/extraction/LP.
- Une donnée manquante reste `NOT_EVALUATED`; aucune valeur manquante n'est remplacée silencieusement par zéro.
- Les bilans énergétiques mécaniques existants sont testés. Le bilan complet de cycle ne peut pas être fermé sans états, débits de refroidissement et pertes synchronisés.

## Phase 2 — Identification H-100

**État : registre existant conservé; traçabilité renforcée dans le dossier.**
- Les valeurs publiées MHI restent séparées des valeurs dérivées.
- Les inerties HP/LP, cartes OEM, débits de refroidissement, lois de commande et données process manquants restent explicitement manquants.
- Les données des autres turbines ne sont pas transférées à H-100.

## Phase 3 — Calibration expérimentale

**État : études publiques conservées; calibration H-100 non réalisée.**
- SMART-GTPP et UCI sont des jeux distincts et non H-100.
- Leurs modèles et métriques sont des benchmarks méthodologiques uniquement.
- Une calibration H-100 exige des mesures H-100 synchronisées et une séparation temporelle ou par campagne entre apprentissage et validation.

## Phase 4 — Validation dynamique et incertitudes

**État : outils livrés pour les données déclarées; validation H-100 non réalisée.**
- Le module `validation_v764.physical_audit` propose une propagation Monte Carlo reproductible à partir de moyennes et écarts-types fournis.
- Les scénarios dynamiques restent limités par l'absence de lois de démarrage et de cartes de couple OEM.
- Les intervalles calculés sont conditionnels aux distributions d'entrée supposées; ils ne sont pas des intervalles de confiance empiriques.

## Phase 5 — Préqualification industrielle

**État : tests logiciels de qualité de télémétrie livrés; préqualification non réalisée.**
- L'audit de lignes SCADA vérifie champs manquants, valeurs non numériques/non finies, doublons et ordre des horodatages ISO.
- Ce contrôle ne prouve ni cybersécurité, ni disponibilité, ni sûreté fonctionnelle, ni compatibilité OPC UA/MQTT en usine.
- Le jumeau reste hors boucle de commande et de protection.

## Commandes

```bash
python -m pytest -q -ra
python -m compileall -q .
python scripts_run_v764_assurance.py
```

## Critères de passage à la phase H-100 expérimentale

Fournir un export SCADA avec horodatage, unités, fréquence d'échantillonnage, indicateurs qualité et au minimum vitesse HP/LP, températures/pressions de stations, débit combustible, débit air si mesuré, charge/couple procédé et états d'exploitation. Les données de calibration et de validation doivent être séparées.
