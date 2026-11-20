# Mitsubishi H-100 — REV6 CAO / STEP / STAR-CCM+

## 1. Objectif et périmètre

REV6 transforme le prototype de visualisation en un paquet de reconstruction géométrique CAO destiné à l'échange STEP, à l'organisation des pièces et à la préparation d'une importation STAR-CCM+.

Cette livraison ne modifie pas le moteur thermodynamique, les équations physiques, les entrées/sorties SCADA ou le backend du jumeau numérique. Elle est indépendante de Three.js : le cœur du livrable est le générateur CAO CadQuery et les fichiers STEP B-rep.

## 2. Livrables

- `cad/build_h100_rev6.py` : générateur paramétrique CadQuery, dimensions en mm.
- `step/assemblies/*.step` : 48 assemblages STEP hiérarchiques avec produits enfants nommés individuellement (993 entrées enfants au total).
- `step/parts/*.step` : 135 fichiers STEP indépendants, un par identifiant de nomenclature, pour import/remplacement unitaire.
- `metadata/BOM_REV6.csv` : nomenclature, sous-système, classification, bounding box, volume, chemin STEP et SHA-256.
- `metadata/ASSEMBLY_TREE_REV6.csv` : relation assemblage → produits enfants nommés.
- `metadata/GEOMETRY_PARAMETERS_REV6.json` : paramètres géométriques et provenance.
- `metadata/COMPONENT_NAMES.txt` : liste des identifiants stables.
- `freecad/Import_H100_REV6_STEP_Assemblies.FCMacro` : import des 48 assemblages, groupes et sauvegarde FCStd dans FreeCAD.
- `starccm/Import_H100_REV6_STEP_Assemblies.java` : macro STAR-CCM+ pour importer les assemblages STEP et préserver/renommer les produits principaux.
- `starccm/STARCCM_IMPORT_WORKFLOW_FR.md` : procédure de préparation STAR-CCM+.

## 3. Architecture H-100 utilisée

La structure publique retenue est :
- compresseur axial : 17 étages publics; la reconstruction les représente par 17 rangées rotor;
- chambre multi-canister : 10 canisters;
- turbine : 2 étages HP et 2 étages LP;
- architecture à deux arbres coaxiaux.

Les 16 rangées de stator inter-étages, la rangée IGV distincte et les 4 rangées de distributeurs turbine sont des choix d'organisation géométrique pour la reconstruction, pas des détails OEM confirmés. La disposition reverse-flow des 10 canisters n'est pas reconstruite comme un circuit interne validé.

## 4. Statut géométrique et provenance

### Faits publics utilisés
Les nombres publics sont : 17 étages axiaux de compresseur, 10 canisters, 4 étages de turbine (2 HP + 2 LP) et deux arbres. Le nombre de rangées d'aubages, leur implantation et leur géométrie détaillée restent des choix de reconstruction.

### Estimations de reconstruction
Toutes les dimensions internes en mm, positions axiales, rayons, profils d'aubes NACA-like, nombres d'aubes par rangée, dimensions de disques, arbres, carters, jeux, paliers, supports, épaisseurs et détails d'injecteurs sont des estimations de reconstruction. L'échelle de 12,9 m est une convention de référence basée sur la longueur de package H-100 50 Hz publiée; le modèle n'a pas été recalé sur un plan constructeur ou un datum OEM.

Les profils d'aubes sont paramétriques et simplifiés. Les 48 assemblages STEP contiennent des produits enfants nommés individuellement : chaque aube de chaque rangée est identifiée (`BLADE_001`, etc.), avec ses disques et autres composants associés. Les 135 STEP autonomes permettent également l'import ou le remplacement pièce par pièce.

### Non certifié
Aucune équivalence OEM, tolérance de fabrication, rugosité, nuance matière, traitement thermique, revêtement, équilibrage, analyse de durée de vie, résistance mécanique, CFD, CHT, FEA ou dynamique rotorique n'est revendiquée. Ce paquet n'est pas libérable en fabrication.

## 5. Unités et format STEP

- Unité géométrique : millimètre.
- STEP émis par Open CASCADE : AP214 (`AUTOMOTIVE_DESIGN`).
- 135 fichiers STEP indépendants et 48 STEP d’assemblage hiérarchiques.
- Les fichiers sont séparés intentionnellement pour permettre l'import, la sélection et le renommage de chaque pièce logique dans l'arbre du logiciel cible.

Les fichiers STEP sont des B-rep neutres. Ils ne transportent pas l'historique paramétrique CadQuery. La source paramétrique reste le script Python et ses paramètres JSON. L'import FreeCAD crée un document FCStd avec des objets B-rep importés; la conservation de la hiérarchie STEP dépend de la version de FreeCAD. Il ne reconstruit pas automatiquement l'historique de features.

## 6. Génération / régénération

Environnement utilisé pour cette livraison : Python 3.13, CadQuery 2.8.0, Open CASCADE 7.9.1.

```bash
python -m pip install cadquery==2.8.0
python cad/build_h100_rev6.py
```

Le script conserve les STEP existants valides (>1 KiB) et saute leur réexport. Supprimer `step/parts/*.step` et `step/assemblies/*.step` avant une régénération complète après modification des paramètres.

## 7. Import FreeCAD

Ouvrir FreeCAD, exécuter `freecad/Import_H100_REV6_STEP_Assemblies.FCMacro` en gardant l'arborescence du paquet. Le macro importe les 48 assemblages et les classe par sous-système; la conservation de la hiérarchie enfant dépend de l'importeur STEP FreeCAD.

## 8. Import STAR-CCM+

Placer le macro `starccm/Import_H100_REV6_STEP_Assemblies.java` dans le dossier de travail STAR-CCM+ ou lancer la macro avec le dossier REV6 comme répertoire de session. Vérifier la signature `PartImportManager.importCadPart(...)` avec le Javadoc livré avec la version STAR-CCM+ installée : l'API varie selon les versions. Le macro importe les 48 assemblages et tente d'appliquer le nom de fichier comme nom de CAD part; la conservation des produits enfants dépend de la version STAR-CCM+ et doit être vérifiée après import.

L'import ne crée pas automatiquement les régions, le domaine fluide, les surfaces inlet/outlet, les interfaces rotor/stator, les modèles physiques ou le maillage. Ces étapes doivent être réalisées et vérifiées dans STAR-CCM+.

## 9. Contrôles réalisés

- 135 lignes de nomenclature et 135 fichiers STEP autonomes correspondants.
- 48 fichiers STEP d'assemblage et 993 produits enfants nommés présents dans la structure STEP.
- En-têtes STEP ISO-10303-21 présents.
- Unités STEP millimètres confirmées dans les fichiers.
- Import B-rep de contrôle effectué avec CadQuery/Open CASCADE sur des échantillons représentatifs : rotor compresseur, stator, liner canister, rotor turbine et carter turbine.
- Contrôle de validité B-rep des formes avant export dans le générateur.
- Macro FreeCAD et macro STAR-CCM+ fournies mais non exécutées : FreeCAD et STAR-CCM+ ne sont pas installés dans l'environnement de génération.
- Pas de validation interactive dans STAR-CCM+; la macro Java doit être vérifiée contre la version installée.

## 10. Sources publiques de configuration

- Mitsubishi Power, H-100 gas turbine product information: https://power.mhi.com/products/gasturbines/lineup/h100
- Mitsubishi Heavy Industries Technical Review, H-100 technical review: https://power.mhi.com/randd/technical-review/pdf/index_35e.pdf
- Siemens community guidance on Java macros and Simulation Operations: https://community.sw.siemens.com/s/article/How-can-I-add-a-Java-macro-to-my-Simulation-Operation-pipeline

Ces références soutiennent l'architecture publique générale et la méthode d'automatisation STAR-CCM+, pas les dimensions internes reconstruites.
