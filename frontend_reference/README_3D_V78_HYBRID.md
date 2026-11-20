# Visualisation 3D hybride H-100 — body CAO REV6

La page `gas_turbine_3d_reference.html` charge désormais le body CAO REV6 dérivé des fichiers STEP. Le modèle web contient 135 composants nommés et 112 520 triangles, répartis dans huit groupes fonctionnels.

## Couplage cinématique

- `HP_ROTOR` suit `state.hp_rpm`.
- `LP_ROTOR` suit `state.rpm`.
- Les deux vitesses restent indépendantes et sont uniquement ralenties pour l'affichage via `ROTOR_VISUAL_SPEED_SCALE`.
- Le facteur d'éclatement et les vues pilotent les groupes REV6 sans modifier les états physiques.
- Les couleurs d'émissivité sont des indicateurs visuels liés aux variables thermiques disponibles; elles ne sont pas une résolution thermique.

## Source géométrique

Le GLB est une tessellation des 135 fichiers STEP REV6 (3 mm, 0,35 rad) et non une géométrie procédurale redessinée. Les STEP B-rep demeurent les sources CAO neutres. Les dimensions internes, profils d'aubes et positions sont des estimations de reconstruction; aucune équivalence OEM ou validation de fabrication n'est revendiquée.

## Liaison avec le modèle

Le pont `/api/h100/state` reste en lecture seule. Lorsqu'un état H-100 conforme au contrat est reçu, les valeurs HP/LP et les grandeurs thermodynamiques disponibles mettent à jour l'interface. Sans instantané, l'interface fonctionne en mode démo local RK4, explicitement signalé. Les calculs physiques Python et le schéma de télémétrie n'ont pas été modifiés par cette révision graphique.

## Lancement

Depuis la racine du projet : `python scripts_serve_h100_3d.py --port 8765`, puis ouvrir `http://127.0.0.1:8765/gas_turbine_3d_reference.html`. Sous Windows, utiliser `start_h100_twin_windows.bat`.
