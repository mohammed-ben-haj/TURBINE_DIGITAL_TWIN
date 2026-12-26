# Visualisation 3D et export du maillage REV6

## Page livrée

La page `visualization_3d/h100_digital_twin_3d.html` est une visualisation Three.js procédurale de l’architecture H-100. Elle expose des vues et indicateurs de démonstration, ainsi qu’une tentative de lecture du point d’état JSON `/api/h100/state`. En l’absence d’état, elle conserve son mode local de démonstration.

Lancer depuis la racine du projet :

```bash
python serve_h100_3d.py --port 8765
```

Puis ouvrir `http://127.0.0.1:8765/`. L’interface charge Three.js depuis un CDN externe.

## Reconstruction CAO REV6

`cad_rev6/cad/build_h100_rev6.py` est le générateur paramétrique de la reconstruction CAO. Il exporte les pièces et assemblages STEP dans `cad_rev6/step/` et met à jour les nomenclatures. Les dimensions internes, profils d’aubes, jeux et détails sont des estimations d’ingénierie et ne sont pas des plans OEM.

Pour générer le maillage de visualisation après génération des STEP :

```bash
python visualization_3d/build_rev6_glb.py
```

Le GLB et son manifeste sont écrits sous `visualization_3d/assets/`. Ce GLB est un export triangulé de visualisation ; la page procédurale livrée ne le charge pas automatiquement. Les STEP B-rep restent les livrables CAO neutres.

## Limites

Aucune CFD, CHT, FEA, analyse rotorique, validation expérimentale ou qualification de fabrication n’est créée par la visualisation. Les résultats graphiques ne doivent pas être interprétés comme des mesures physiques.
