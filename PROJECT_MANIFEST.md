# Manifeste du projet nettoyé

- **Nom** : Turbine Digital Twin H-100
- **Version livrée** : 7.8-REV6
- **Statut** : prototype de recherche et d’ingénierie, non qualifié industriellement
- **Point d’entrée générique** : `main.py`
- **Visualisation locale** : `serve_h100_3d.py` → `visualization_3d/h100_digital_twin_3d.html`
- **Modèle mécanique H-100** : `h100/`
- **Reconstruction CAO** : `cad_rev6/`
- **Tests logiciels** : `tests/`

## Sources conservées

Configurations, code source, tests actifs, fichiers de données publics attribués, courbes H-100 digitalisées, modèles CSV d’entrée, générateurs CAO/GLB et scripts de lancement.

## Fichiers générés non inclus

Les STEP de pièces/assemblages, le GLB, les caches de maillage, les environnements Python, les fichiers temporaires et les rapports calculés localement ne sont pas inclus. Ils peuvent être générés avec les scripts documentés.

## Politique de version

La distribution contient un seul état du code. Les dossiers de validations historiques et les rapports de campagnes antérieures ont été retirés. Les identifiants d’API historiques encore présents dans certaines classes Python sont conservés pour ne pas casser les appels internes ; ils ne constituent pas des copies alternatives du projet.
