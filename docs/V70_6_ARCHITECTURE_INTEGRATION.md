# V70.6 — Restructuration architecturale et intégration logicielle

## Périmètre strict

V70.6 est une évolution logicielle de V70.5. Elle ne revendique aucune amélioration de fidélité physique. Les équations, corrélations, paramètres nominaux et critères numériques du modèle V70.5 sont conservés. Le but est de rendre le chargement de configuration explicite, d'isoler le solveur de matching et de documenter le statut réel d'intégration des sous-systèmes.

## Changements réalisés

1. `core/configuration.py` : charge `config/engineering.yaml`, construit une configuration typée et vérifie les domaines/valeurs numériques avant création du modèle.
2. `V70EngineeringModel.from_config(...)` : construit les composants depuis cette configuration. Les arguments CLI `--combustion-mode`, `--compressor-map` et `--turbine-map` sont des surcharges explicites.
3. `main.py` : charge désormais le YAML (option `--config`) et construit également le point nominal CLI depuis `operating_conditions`.
4. `core/services/matching_solver.py` : isole le solveur `least_squares`. Les inconnues, résidus, échelles, bornes, tolérances et critères d'acceptation reprennent ceux de V70.5.
5. `core/engineering_model.py` reste la façade publique et l'orchestrateur. Les imports historiques `from core.engineering_model import ...` restent valides.
6. Tests supplémentaires : lecture YAML, construction depuis configuration, rejet de configuration physiquement invalide.

## Matrice d'intégration logicielle

| Sous-système | Statut V70.6 | Rôle |
|---|---|---|
| Compresseur, turbine, bleed, combustion, arbre | Intégré au chemin nominal | Calcul physique appelé par `_evaluate` |
| Audit de bilans | Intégré au chemin nominal | Vérification masse/puissance/énergie selon mode |
| Détection d'anomalies / surveillance | Intégré partiellement | Alarmes et statut de marge; pas de ligne de pompage constructeur fournie |
| Solveur de matching | Intégré via `core.services` | Résolution du point de fonctionnement couplé |
| Calibration Stodola / cartes | Services explicites | Appel sur demande; pas d'auto-calibration à chaque simulation |
| EnKF | Outil autonome | Pas de modèle d'observation terrain validé branché au cycle nominal |
| Réseau thermique | Module autonome | Pas activé dans le bilan nominal V70.6 |
| Durabilité / consommation de vie | Analyse optionnelle autonome | Ne constitue pas une prédiction de durée de vie validée |
| FMEA / garde sécurité | Analyse/guard autonome | Ne constitue ni certification SIL ni fonction instrumentée de sécurité certifiée |

La présence d'un module dans le dépôt ne signifie donc pas qu'il est exécuté dans chaque simulation.

## Configuration

`config/engineering.yaml` devient la source de configuration du point d'entrée CLI et de `V70EngineeringModel.from_config`. Les paramètres du point nominal sont regroupés dans `operating_conditions`. Les champs du YAML qui décrivent le statut de calibration, les exigences de provenance ou les limites de validation restent des métadonnées de gouvernance : ils ne sont pas transformés en coefficients physiques.

Pour un usage scripté, l'ancienne construction directe `V70EngineeringModel(...)` reste disponible et conserve ses valeurs par défaut V70.5. Pour une construction reproductible, utiliser `V70EngineeringModel.from_config()`.

## Limites connues

- La configuration Cantera peut être chargée même si Cantera n'est pas installé; l'exécution Cantera échoue explicitement dans ce cas.
- Les cartes illustratives et la référence Stodola de démonstration ne deviennent pas des données OEM par le fait d'être configurées.
- Les modules optionnels ne sont pas activés automatiquement faute d'interfaces d'observation et de paramètres identifiés.
- Les champs de configuration de sécurité/FMEA n'impliquent aucune conformité SIL.

## Vérification de non-régression

Les tests existants V70.5 sont conservés. Les nouveaux tests vérifient le mapping de configuration et les validations. Le solveur a été extrait sans modification volontaire de ses calculs et de ses seuils. La comparaison numérique complète avec un environnement Cantera installé reste à effectuer si la dépendance est absente.
