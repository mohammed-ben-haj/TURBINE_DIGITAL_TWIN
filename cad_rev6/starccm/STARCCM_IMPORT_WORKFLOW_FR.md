# STAR-CCM+ — procédure d'import REV6

## Contenu CAO
- `step/assemblies/` : 48 fichiers STEP d'assemblage nommés, à importer en priorité.
- Les produits enfants sont nommés individuellement dans le STEP : disques, pales (`BLADE_001`, `BLADE_002`, etc.), stators, canisters, liners, injecteurs et swirlers.
- `step/parts/` : 135 STEP autonomes, un par identifiant de nomenclature, pour les imports pièce par pièce ou le remplacement d'une pièce.
- Unités : millimètres. Schéma STEP émis par Open CASCADE : AP214 (`AUTOMOTIVE_DESIGN`).

**Ne pas importer simultanément `assemblies/` et `parts/` dans le même modèle**, sinon la géométrie sera dupliquée.

## Import automatisé
1. Extraire l'archive REV6 sans déplacer `step/assemblies/`.
2. Ouvrir une simulation STAR-CCM+ vide ou une copie de travail.
3. Placer `Import_H100_REV6_STEP_Assemblies.java` à la racine du dossier extrait.
4. Vérifier la signature `PartImportManager.importCadPart(...)` avec le Javadoc de la version STAR-CCM+ installée. Les signatures peuvent varier selon les versions.
5. Exécuter la macro depuis STAR-CCM+ ou en batch avec la version locale.
6. Vérifier les 48 assemblages importés, leurs produits enfants et leurs noms. L'importeur STEP doit préserver la structure de produits; si la version installée l'aplatit, importer les fichiers de `step/parts/` séparément.

## Réglages d'import proposés
- Import CAD / STEP, géométrie exacte B-rep.
- Détection d'arêtes vives : `SharpEdges`.
- Tolérance de couture indicative : `1e-5` (unité et interprétation à confirmer selon le réglage/version STAR-CCM+).
- Tessellation d'affichage : niveau 2 dans le template; augmenter pour l'inspection visuelle, sans confondre tessellation d'affichage et précision B-rep.

## Étapes suivantes dans STAR-CCM+
1. Inspecter les unités et l'enveloppe globale.
2. Vérifier la conservation des noms de produits et la hiérarchie d'assemblage.
3. Créer des groupes de pièces par sous-système depuis la nomenclature.
4. Contrôler les intersections/contacts et les petits détails qui dégradent le maillage.
5. Préparer séparément les surfaces de limites et les interfaces.
6. Construire les volumes fluides (inlet, compresseur, combusteur, turbine, exhaust) par extraction/volume-enclosure adaptée.
7. Faire une étude de sensibilité de maillage avant tout résultat CFD.

**Important :** l'import STEP ne crée pas automatiquement le domaine fluide, les interfaces rotor/stator, les régions, les conditions limites ni le maillage. Les géométries de refroidissement ne sont pas des passages internes calculés. Les fichiers STEP fournis ne constituent pas une validation CFD ou une autorisation de fabrication.
