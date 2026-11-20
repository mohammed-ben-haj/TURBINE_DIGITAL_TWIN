# Jumeau numérique H-100 — intégration du body CAO REV6

## Résultat

La page Three.js de référence du jumeau numérique V7.8 charge maintenant le body reconstruit en CAO REV6 au format glTF binaire (`frontend_reference/assets/h100_rev6_body.glb`). Le body n'est plus une géométrie procédurale utilisée comme représentation principale lorsque l'asset REV6 est disponible.

- 135 composants STEP source convertis en 135 nœuds de maillage nommés.
- 8 groupes fonctionnels : HP_ROTOR, LP_ROTOR, STATOR, CASING, COMBUSTOR, COMPRESSOR, TURBINE, SKID.
- 112 520 triangles au total, tessellation d'affichage à 3 mm / 0,35 rad.
- Conversion mm → m et centrage axial dans le repère de visualisation.
- Les groupes HP et LP tournent séparément avec `state.hp_rpm` et `state.rpm`.
- Les vues extérieure/coupe/éclatée et l'inspection par clic sont raccordées aux groupes REV6.
- L'indicateur de chargement confirme que le body REV6 a été chargé ou signale le retour au modèle procédural.

## Ce qui n'a pas été modifié

Le solveur, les équations thermodynamiques, les entrées/sorties, l'adaptateur SCADA et le contrat JSON `/api/h100/state` n'ont pas été modifiés. La télémétrie demeure en lecture seule. Si aucun état H-100 n'est disponible, l'interface conserve explicitement son mode démo local RK4.

## Lancement sous Windows

Double-cliquer sur `start_h100_twin_windows.bat`. Le serveur local démarre sur `http://127.0.0.1:8765/` et ouvre la page du jumeau numérique. Python 3 doit être installé. La page utilise les CDN Three.js / OrbitControls / GLTFLoader existants, donc une connexion Internet est nécessaire pour ces bibliothèques externes.

## Lancement manuel

Depuis la racine du projet :

```bash
python scripts_serve_h100_3d.py --port 8765
```

Puis ouvrir `http://127.0.0.1:8765/gas_turbine_3d_reference.html`.

## Recompiler le maillage web

Le STEP reste la source CAO neutre de référence. Le GLB est un dérivé triangulé destiné à l'affichage WebGL. Pour le régénérer, installer CadQuery 2.8.0, trimesh et NumPy, puis lancer :

```bash
python visualization_3d/build_rev6_glb.py --step-dir /chemin/REV6/step/parts --bom /chemin/REV6/metadata/BOM_REV6.csv
```

Le script utilise un cache de maillage dans `visualization_3d/mesh_cache/` et écrit le GLB dans `frontend_reference/assets/`.

## Limites d'ingénierie

Les dimensions internes, profils d'aubes, positions et détails du body REV6 restent des estimations de reconstruction, non des données OEM certifiées. Le GLB est une tessellation d'affichage et ne remplace pas les STEP B-rep pour la CAO. Les particules et couleurs thermiques restent des indicateurs visuels ; aucune CFD, CHT, FEA, analyse rotorique ou validation expérimentale n'est créée par cette intégration. La géométrie n'est pas libérable en fabrication.
