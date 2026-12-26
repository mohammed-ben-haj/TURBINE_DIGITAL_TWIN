# Workflow d’ingénierie

## Environnement

Installer les dépendances depuis la racine du dépôt avec `python -m pip install -r requirements.txt`, puis les outils de test avec `python -m pip install -r requirements-dev.txt`.

## Contrôles logiciels

```bash
python -m compileall -q .
python -m pytest -q
```

## Modèle générique et composants

`python main.py --help` expose le point d’entrée du modèle thermodynamique générique. Les utilitaires `calibrate_stodola.py`, `validate_map_holdout.py`, `validate_stodola_holdout.py` et `validate_scada.py` séparent les données d’ajustement des données de validation.

## Branche H-100

- `run_h100_reference.py` : intégration mécanique HP/LP à partir des couples fournis.
- `process_h100_scada.py` : ingestion CSV, contrôle de provenance et export d’un état JSON.
- `validate_h100_holdout.py` : validation chronologique sur un holdout distinct.
- `analyze_gas_path.py` : analyse de mesures de stations et calculs de chemin des gaz.
- `serve_h100_3d.py` : page 3D locale et endpoint de télémétrie en lecture seule.

Les inerties de rotor, couples procédé, débits et mesures thermodynamiques doivent être mesurés, publiés ou identifiés ; aucun champ absent n’est remplacé silencieusement par une valeur supposée.

## Campagnes multi-régimes et données publiques

`run_regime_campaign.py` produit un balayage numérique synthétique utile aux tests de cohérence, mais qui ne représente pas une campagne machine. Les benchmarks SMART-GTPP et UCI sont indépendants de H-100 et doivent rester dans leurs domaines de validité propres.

## Génération CAO

Le générateur `cad_rev6/cad/build_h100_rev6.py` produit les pièces et assemblages STEP à partir de la reconstruction paramétrique. L’exporteur `visualization_3d/build_rev6_glb.py` convertit les STEP en GLB pour un usage visuel. Les livrables STEP/GLB volumineux sont générés localement et ne sont pas inclus dans cette archive.
