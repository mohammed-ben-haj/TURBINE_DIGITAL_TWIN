# V7.8 — Extension de visualisation 3D hybride

## Résultat

La visualisation Three.js de référence a été enrichie sans remplacer son identité graphique ni modifier le cœur physique Python. Les composants internes sont désormais organisés autour de deux groupes rotatifs séparés : HP et LP. Les deux vitesses sont animées indépendamment à partir de `state.hp_rpm` et `state.rpm`.

Trois modes de visualisation sont disponibles depuis la barre inférieure :

- **Vue extérieure** : carter cylindrique extérieur complet.
- **Coupe longitudinale** : carter partiellement ouvert pour voir les composants internes.
- **Vue éclatée** : décalage visuel contrôlé des carters, stators, chambres et rotors.

Les vues existantes par sous-ensemble (admission, compresseur, combustion, turbine, échappement) sont conservées.

## Améliorations géométriques

- Aubages procéduraux courbes et effilés pour les rangées mobiles.
- Rangées fixes de stator au compresseur et distributeurs de turbine.
- Représentation schématique de l'arbre HP et d'un arbre LP tubulaire coaxial.
- Détails d'injecteurs et de swirlers dans les chambres de combustion.
- Lèvre d'entrée et diffuseur d'échappement.

La géométrie extérieure/carter existante est conservée et complétée par une enveloppe extérieure dédiée à la vue fermée.

## Intégration et protection du modèle physique

Aucun fichier du cœur thermodynamique ou mécanique Python n'a été modifié. Les animations utilisent l'état déjà présent dans l'interface. En télémétrie H-100, les vitesses HP et LP sont lues séparément dans le contrat JSON existant. Le serveur de télémétrie demeure en lecture seule.

## Lancement

À la racine du projet :

```bash
python scripts_serve_h100_3d.py --port 8765
```

Ouvrir ensuite : `http://127.0.0.1:8765/gas_turbine_3d_reference.html`.

La page charge Three.js r128, OrbitControls, Tailwind et Font Awesome via les CDN déjà utilisés par l'interface de référence ; une connexion Internet peut être nécessaire.

## Révision 3D — synchronisation et flux

La révision ajoute et sécurise les points suivants :

- Rotation HP/LP indépendante autour de l'axe X, à partir de `state.hp_rpm` et `state.rpm`.
- Facteur d'échelle d'animation graphique `0.075` pour éviter l'aliasing visuel à 3 000–4 500 tr/min. Cette échelle ne modifie jamais les RPM physiques affichés ni les données télémétriques.
- Deux systèmes de particules distincts : air d'admission piloté par `state.air_flow`, gaz d'échappement piloté par le régime LP et le débit d'air.
- Ajout de huit ailettes de swirl schématiques par chambre autour de la tête d'injecteur.
- Vue éclatée étendue aux ensembles d'admission et d'échappement ; les déplacements restent strictement graphiques.
- Clics sur les panneaux de l'interface exclus du raycasting 3D.
- Mapping JSON complété avec les pilotes de flux, les groupes mobiles et les limites d'interprétation.

## Vérifications

- Syntaxe JavaScript des scripts intégrés : réussie (`node --check`).
- Tests de contrat 3D ajoutés : six tests réussis.
- Suite de tests Python : 153 réussis, 1 ignoré (Cantera absent).
- Compilation Python : réussie.
- Vérification visuelle interactive dans un navigateur : non exécutée dans cet environnement ; un essai local reste nécessaire.

## Limites importantes

Cette livraison est une **géométrie procédurale 3D de niveau conceptuel/mécanique visuel**, pas un modèle CAO constructeur. Les profils d'aubages, le nombre d'étages et les dimensions ne sont pas certifiés conformes à la Mitsubishi H-100. Les particules représentent visuellement les flux ; elles ne sont pas issues d'un calcul CFD. Les couleurs thermiques ne sont pas une simulation de transfert thermique.

Pour atteindre une fidélité constructeur, il faudra disposer de plans d'ensemble et de détails fiables ou de fichiers CAO autorisés, puis remplacer les éléments schématiques en conservant la hiérarchie et le mapping des variables.
