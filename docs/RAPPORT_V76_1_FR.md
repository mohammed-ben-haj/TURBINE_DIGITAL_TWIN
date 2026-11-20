> **Note historique :** ce rapport décrit l'état V7.6.1 avant la correction de provenance HP. La V7.6.2 ajoute la vitesse HP 4 580 rpm depuis le MHI Technical Review Vol.54 No.3 (2017), ainsi qu'un couplage thermodynamique réduit. Voir `V762_PLAN_EXECUTION_FR.md`.

# Rapport de correction — V7.6.1 H-100 Mechanical Reference

## Résumé

La branche H-100 a été corrigée pour ne conserver que les valeurs publiées dans la fiche `H100Mechanical Drive (1).pdf` fournie dans le projet. Le modèle générique V7.5 et sa visualisation 3D de référence sont conservés; la branche H-100 reste un module mécanique réduit distinct.

## Corrections appliquées

1. Retrait de la vitesse nominale HP codée en dur (4 580 rpm), absente de la fiche H-100 Mechanical Drive fournie.
2. Retrait des valeurs de débit et température d'échappement précédemment reprises d'une autre table documentaire, afin de ne pas les mélanger avec les ratings mécaniques de la brochure.
3. Correction de la description des étages : la fiche indique les premier et deuxième étages HP refroidis par air et le troisième nozzle LP refroidi par air. Le code ne prétend plus qu'il existe deux étages LP.
4. Ajout des données de référence ISO : 101,3 kPa, 15 °C, 60 % HR, gaz naturel et puissance mesurée au bout d'arbre turbine.
5. Ajout du NOx publié : 9 ppm à 15 % O2.
6. Conservation des deux variantes de puissance/vitesse et de leurs plages LP.
7. Amélioration du solveur mécanique : arrêt sans inversion artificielle, calcul du déplacement angulaire et bilan de travail/énergie cinétique pour chaque arbre.
8. Ajout d'un script CLI H-100 distinct du solveur thermodynamique générique.

## Valeurs de référence retenues

| Donnée | 60 Hz | 50 Hz |
|---|---:|---:|
| Puissance à l'arbre | 107 650 kW | 119 900 kW |
| Vitesse LP nominale | 3 600 rpm | 3 000 rpm |
| Plage LP | 2 520–3 780 rpm | 2 100–3 150 rpm |
| Rendement LHV | 38,9 % | 38,9 % |
| Heat rate | 9 256 kJ/kWh | 9 266 kJ/kWh |
| NOx | 9 ppm @15 % O2 | 9 ppm @15 % O2 |

Le couple LP nominal est calculé par `T=P/omega`; ce résultat est dérivé, non mesuré. Les inerties et couples restent des entrées externes obligatoires ou fournies par l'utilisateur.

## Vérifications exécutées

- `python -m compileall -q .` : réussi.
- `python -m pytest -ra -o addopts=''` : **123 passed, 1 skipped** sur 124 tests collectés.
- Test ignoré : dépend de Cantera, non installé dans l'environnement d'exécution.
- `python main.py --help` : réussi.
- `python scripts_run_h100_reference.py --help` : réussi.

Les tests H-100 couvrent les données de référence, les plages LP, l'indépendance des deux équations mécaniques, la fermeture numérique du bilan énergétique, l'arrêt sans inversion, la validation des entrées et l'absence de mutation partielle en cas d'échantillon invalide.

## Limites qui restent ouvertes

- Aucune inertie HP/LP publiée dans la fiche utilisée.
- Aucun couple HP/LP mesuré ou calculé depuis le chemin des gaz.
- Aucune carte OEM du compresseur axial, de la turbine HP, de la section LP ou du compresseur LNG.
- Pas de loi de démarrage, de commande fuel, de régulation vitesse/charge ou de protections OEM reproduites.
- Pas de calibration sur SCADA H-100, ni de validation expérimentale indépendante.
- La branche H-100 n'est pas encore un solveur thermodynamique complet H-100 et n'est pas connectée au frontend 3D générique.

## Conclusion de statut

Cette livraison est une **référence mécanique H-100 corrigée et testée au niveau logiciel**. Elle améliore la traçabilité et la cohérence des équations mécaniques, mais ne démontre pas la fidélité prédictive sur une machine réelle et ne constitue pas une qualification industrielle ou SIL.
