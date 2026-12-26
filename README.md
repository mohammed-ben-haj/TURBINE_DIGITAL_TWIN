# Turbine Digital Twin H-100 — 7.8-REV6

**Prototype de recherche et d’ingénierie.** Ce dépôt réunit un noyau thermodynamique générique, un modèle mécanique H-100 à deux arbres, des outils de traitement SCADA, des utilitaires de calibration et une visualisation 3D locale.

## Démarrage

Python 3.11 ou 3.12 est recommandé.

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate
# Linux/macOS : source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

Vérifier l’installation :

```bash
python -m compileall -q .
python -m pytest -q
python -m pytest -q cad_rev6/tests
python main.py --help
```

Le calcul Cantera nécessite également le mécanisme `gri30.yaml` fourni par Cantera. Les fonctions de calibration nécessitent les dépendances déclarées dans `requirements.txt`.

## Lancer la visualisation H-100

Sous Windows, exécuter `start_h100_twin_windows.bat`. Sur Linux/macOS :

```bash
python serve_h100_3d.py --port 8765
```

Ouvrir ensuite `http://127.0.0.1:8765/`. La page 3D est une visualisation procédurale Three.js, avec un pont JSON local en lecture seule à `/api/h100/state`. Les bibliothèques Three.js sont chargées depuis un CDN : une connexion Internet est nécessaire pour les charger.

Pour produire un état depuis un CSV SCADA, consulter :

```bash
python process_h100_scada.py --help
```

Le format d’entrée est décrit dans `templates/h100/h100_scada_measurements_template.csv`. Les inerties HP/LP et les conditions initiales doivent être fournies explicitement. Le serveur ne commande pas la turbine et n’écrit pas dans un système industriel.

## Commandes d’ingénierie principales

```bash
python run_h100_reference.py --help
python analyze_gas_path.py --help
python calibrate_stodola.py --help
python validate_h100_holdout.py --help
python validate_scada.py --help
python validate_map_holdout.py --help
python run_regime_campaign.py --help
```

Les outils de calibration publique sont séparés du modèle H-100 :

```bash
python calibrate_smart_gtpp.py data/public/SMART-GTPP/GTPP-DATASET.csv
python evaluate_uci_holdout.py data/public/UCI_Micro_Gas_Turbine/combined_train_test.csv
```

Une campagne consolidée de benchmark peut être lancée depuis la racine du dépôt avec `python -m calibration.public_data_campaign`. Les résultats sont générés dans `reports/public_data_calibration/` ; `--output-dir` permet de choisir un autre dossier. Les données SMART-GTPP et UCI concernent des machines distinctes et leurs coefficients ne sont pas transférés à H-100.

## Structure du dépôt

| Dossier | Contenu |
|---|---|
| `core/`, `physics/` | Configuration, orchestration et modèles physiques génériques |
| `h100/` | Référence mécanique H-100, couplage thermodynamique et adaptateur SCADA |
| `calibration/`, `identification/` | Ajustement de paramètres, cartes et identification dynamique |
| `validation/`, `diagnostics/`, `reliability/` | Bilans, qualité des données, validation indépendante et surveillance |
| `materials/`, `safety/` | Modèles de durabilité et fonctions de screening sécurité |
| `visualization_3d/` | Page 3D, mapping et exporteur optionnel du maillage REV6 |
| `cad_rev6/` | Générateur CAO paramétrique et nomenclature de la reconstruction REV6 |
| `data/public/` | Jeux de données et références publiques avec attribution |
| `templates/` | Modèles CSV pour les données expérimentales et SCADA |
| `tests/` | Tests logiciels automatisés |
| `reports/` | Destination des rapports créés à l’exécution ; aucun ancien rapport n’est livré |

Le manifeste de contenu est dans `PROJECT_MANIFEST.md`. Les principes de calcul, les limites et les sources sont documentés dans `docs/`.

## Génération CAO optionnelle

Le générateur CAO requiert CadQuery. Depuis la racine :

```bash
python cad_rev6/cad/build_h100_rev6.py
```

Il génère les composants et assemblages STEP ainsi que les métadonnées dans `cad_rev6/step/` et `cad_rev6/metadata/`. Le convertisseur web optionnel est lancé séparément :

```bash
python visualization_3d/build_rev6_glb.py
```

Le maillage GLB est un dérivé de visualisation, pas une source CAO B-rep. La page 3D livrée utilise actuellement sa géométrie procédurale et ne charge pas automatiquement ce GLB.

## Limites et statut

- Le projet est un prototype de recherche : les tests logiciels ne démontrent pas la précision d’une turbine réelle.
- Le modèle H-100 n’est pas calibré sur une campagne SCADA H-100 indépendante. Les inerties, cartes OEM, répartitions de débit, lois de démarrage et certaines données procédé restent à fournir.
- Les courbes numérisées depuis une brochure sont approximatives et ne sont pas des tables OEM certifiées.
- Les dimensions internes du modèle CAO REV6 sont des reconstructions d’ingénierie estimées, non des plans de fabrication OEM.
- Aucune qualification SIL, commande de machine, CFD, CHT, FEA, analyse rotorique complète ou validation expérimentale n’est revendiquée.

Voir `docs/H100_MECHANICAL_DRIVE_REFERENCE_FR.md`, `docs/ARCHITECTURE_AND_PROVENANCE.md` et `docs/PUBLIC_DATA_CALIBRATION.md`.

## Licence

Le code est distribué sous licence MIT (`LICENSE.txt`). Les jeux de données et documents tiers conservent leurs propres conditions ; voir `data/public/SOURCES_AND_LICENSES.md`.
