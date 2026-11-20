# FreeCAD — assemblages H-100 REV6

Lancer `Import_H100_REV6_STEP_Assemblies.FCMacro` depuis FreeCAD en conservant l'arborescence du paquet. Le macro importe les 48 fichiers STEP d'assemblage situés dans `step/assemblies/`, les classe par sous-système et sauvegarde `freecad/H100_REV6_IMPORTED.FCStd`.

Les STEP d'assemblage contiennent une structure de produits nommés : les rangées d'aubes comportent des enfants nommés individuellement (`...BLADE_001`, `...BLADE_002`, etc.), et les disques, injecteurs, liners et autres éléments portent leurs identifiants de nomenclature. La conservation exacte de cette hiérarchie dépend de la version de l'importeur STEP FreeCAD.

Les 135 STEP indépendants de `step/parts/` restent disponibles pour un import pièce par pièce.

Les objets importés sont des B-rep STEP, pas un historique natif de features FreeCAD. La source paramétrique est `cad/build_h100_rev6.py` (CadQuery); les paramètres sont dans `metadata/GEOMETRY_PARAMETERS_REV6.json`.
