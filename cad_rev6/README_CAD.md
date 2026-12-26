# Reconstruction CAO H-100 — REV6

## Contenu

- `cad/build_h100_rev6.py` : générateur paramétrique CadQuery.
- `metadata/BOM_REV6.csv` : nomenclature des composants.
- `metadata/ASSEMBLY_TREE_REV6.csv` : structure des assemblages.
- `metadata/GEOMETRY_PARAMETERS_REV6.json` : paramètres géométriques et provenance.
- `freecad/` et `starccm/` : automatisations d’import des assemblages STEP.
- `tests/test_rev6_package.py` : tests optionnels exécutables une fois les fichiers STEP générés.

## Génération

Installer les dépendances de `cad_rev6/requirements.txt` puis lancer depuis la racine du projet :

```bash
python cad_rev6/cad/build_h100_rev6.py
```

Les fichiers STEP sont produits dans `cad_rev6/step/`. Les tests CAO séparés se lancent ensuite avec `python -m pytest cad_rev6/tests -q`.

## Périmètre

L’architecture publique est utilisée pour les nombres d’étages et de chambres. Les dimensions internes, profils d’aubes, nombres de pales, jeux, paliers, arbres et détails sont des estimations d’ingénierie. Ils ne sont pas des plans OEM certifiés, ne sont pas libérables en fabrication et ne constituent pas une validation CFD, CHT, FEA ou rotor-dynamique.
