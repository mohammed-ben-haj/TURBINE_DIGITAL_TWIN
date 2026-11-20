# Rapport technique — V7.8 3D Hybrid REV3 Detail

## Objectif

Renforcer fortement le niveau de détail du body 3D en conservant la silhouette générale, l'implantation des modules, les vues et les liaisons cinématiques de la REV2. Cette évolution est une amélioration de géométrie et de présentation uniquement. Le cœur thermodynamique, les modèles physiques, les interfaces SCADA et les variables d'entrée/sortie ne sont pas modifiés.

## Modifications réalisées

### Géométrie des aubages
- Remplacement de l'extrusion plate stylisée par une géométrie 3D loftée sur neuf sections radiales.
- Profil de type NACA simplifié, avec variation de corde, épaisseur, flèche et vrillage selon la hauteur.
- Application à tous les aubages rotor du compresseur et de la turbine, ainsi qu'aux rangées de stators et distributeurs.
- Les nombres d'étages et les affectations HP/LP existants sont conservés.

### Compresseur
- Détails de moyeux et épaules de disques.
- Anneaux de bord et cercles de fixations schématiques.
- Conservation des dix rangées rotor et des rangées fixes existantes.

### Chambre de combustion
- Dômes d'injecteurs plus détaillés.
- Conservation des swirlers et de leurs huit ailettes schématiques par chambre.
- Ajout de bandes de refroidissement et de perforations de dilution/refroidissement représentatives.
- Conservation des dix chambres canisters existantes.

### Turbines HP et LP
- Détails des voiles de roues, anneaux de bord et cercles de fixation.
- Ajout d'anneaux de bout d'aubes schématiques sur les rangées rotatives.
- Les deux groupes rotatifs restent distincts et commandés par les variables HP/LP déjà présentes.

### Carter et auxiliaires
- Anneaux de brides, raidisseurs longitudinaux, couvercles d'inspection et boulonnerie représentative.
- Ajout de trois ensembles de paliers/supports schématiques.
- Détails de brides d'admission et d'échappement, ainsi que de raidisseurs du diffuseur.
- La silhouette et les positions principales de l'assemblage sont conservées.

## Éléments explicitement préservés

- Corps 3D général et implantation longitudinale des modules.
- Vues extérieure, coupe et éclatée.
- Groupes HP et LP indépendants.
- Rotation HP pilotée par `state.hp_rpm` et LP par `state.rpm`, avec facteur d'échelle visuel documenté.
- Flux particulaires qualitatifs pilotés par les états disponibles.
- Aucun changement des équations thermodynamiques, du modèle physique, de SCADA ou des contrats API.

## Vérification et limites

Les géométries d'aubages sont des profils génériques de type NACA simplifié, pas des profils OEM mesurés. Les positions de brides, fixations, perforations, paliers et raidisseurs sont des détails visuels indicatifs. Aucun plan CAO Mitsubishi, tolérance de fabrication, calcul de résistance, validation CFD ou validation aérothermique n'est revendiqué.

La validation automatisée vérifie les contrats statiques et la syntaxe JavaScript. Elle ne remplace pas une inspection visuelle dans un navigateur WebGL : aucun rendu navigateur interactif n'est certifié par ce rapport.

## Résultat attendu

Une visualisation nettement plus riche et lisible, avec des composants qui présentent des volumes, arêtes, surfaces et détails mécaniques plus crédibles, sans modifier le comportement du jumeau numérique.
