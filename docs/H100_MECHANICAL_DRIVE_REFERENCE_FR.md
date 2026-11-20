# Référence H-100 — entraînement mécanique LNG (V7.6.1)

## Objet et périmètre

Cette branche ajoute une représentation mécanique à deux arbres de la Mitsubishi Power H-100 Mechanical Drive. Elle reste séparée du solveur thermodynamique générique V7.5 : elle ne prétend pas résoudre automatiquement les couples générés par le chemin des gaz.

Le document Mitsubishi fourni indique : compresseur axial de 17 étages, chambre de combustion reverse-flow à 10 cans, deux arbres sans réducteur, premier et deuxième étages de turbine HP refroidis par air et troisième nozzle refroidi par air dans la section LP. Le document ne donne pas une carte de composants ni une inertie rotorique. Le code n'invente donc ni inerties ni vitesse nominale HP. Il n'affirme pas non plus un nombre d'étages LP distinct qui ne serait pas explicitement établi par la fiche.

## Données constructeur publiées

| Paramètre | Variante 60 Hz | Variante 50 Hz |
|---|---:|---:|
| Puissance à l'arbre | 107 650 kW | 119 900 kW |
| Vitesse LP nominale | 3 600 rpm | 3 000 rpm |
| Plage LP | 2 520–3 780 rpm | 2 100–3 150 rpm |
| Rendement thermique LHV | 38,9 % | 38,9 % |
| Heat rate | 9 256 kJ/kWh | 9 266 kJ/kWh |
| NOx | 9 ppm à 15 % O2 | 9 ppm à 15 % O2 |

Conditions ISO de la brochure : 101,3 kPa, 15 °C et 60 % HR. Combustible : gaz naturel. Les puissances sont spécifiées au bout d'arbre de la turbine à gaz, et non à la sortie d'un alternateur.

Le couple nominal LP est calculé dans `reference_point()` par `T=P/omega`. Il s'agit d'une conversion dérivée de deux valeurs publiées, pas d'une mesure de couple indépendante.

## Équations mécaniques

\[
J_{HP}\dot\omega_{HP}=T_{HPT}-T_C-T_{HP,loss}
\]
\[
J_{LP}\dot\omega_{LP}=T_{LPT}-T_{proc}-T_{LP,loss}
\]

Les couples sont fournis comme entrées externes. Ils ne sont pas calculés à partir des cartes de compresseur ou de turbine. Les inerties HP et LP sont obligatoires à l'instanciation, car elles ne figurent pas dans la brochure fournie.

L'intégration suppose des couples constants sur le pas de temps. La vitesse ne peut pas devenir négative. Si le couple net freine le rotor jusqu'à l'arrêt avant la fin du pas, le déplacement angulaire est limité à l'instant d'arrêt. Le code calcule un bilan d'énergie cinétique rotorique et expose le résidu numérique.

## Traçabilité des données et limites

- `PUBLISHED`: puissance, vitesse LP, rendement LHV, heat rate, NOx, conditions ISO et architecture explicitement décrits dans la brochure.
- `DERIVED`: couple nominal LP calculé avec `T=P/omega`.
- `USER_OR_OEM_INPUT_REQUIRED`: inerties, couples instantanés, cartes, mesures de station, charge compresseur de procédé et lois de commande.
- `NOT_PUBLISHED_IN_INPUT_BROCHURE`: vitesse nominale HP, limites HP et inerties rotorique.

Aucun débit d'échappement ni température d'échappement n'est ajouté au jeu de référence, car ces valeurs ne figurent pas dans la fiche H-100 Mechanical Drive fournie.

## Données requises pour aller au-delà du modèle mécanique réduit

1. Inerties HP et LP et limites mécaniques approuvées.
2. Cartes OEM du compresseur axial, de la turbine HP, de la section LP et du compresseur de procédé LNG.
3. Débits d'air et de combustible, composition/LHV du gaz, températures et pressions aux stations.
4. Puissances/couples mesurés et horodatages synchronisés.
5. Loi de commande fuel, séquence de démarrage, limites d'accélération, température, vitesse et protections.
6. Données SCADA séparées entre calibration et validation indépendante.

Le fichier `templates/h100/h100_scada_measurements_template.csv` fournit un schéma initial de collecte. `templates/h100/rotor_inertia_and_map_register.csv` suit les données OEM manquantes.

## Statut

`REFERENCE_MODEL_NOT_OEM_CALIBRATED`. Les tests vérifient la validation des entrées, les deux bilans de couple, l'arrêt sans inversion de rotation et la fermeture énergétique numérique. Ils ne constituent ni une validation expérimentale H-100, ni une qualification industrielle, ni une fonction de protection certifiée.


## Complément V7.6.2 — vitesse HP et séparation des sources

La vitesse nominale HP de **4 580 rpm** est maintenant intégrée avec une provenance distincte : elle provient du *MHI Technical Review*, Vol. 54 No. 3 (2017), tableau des spécifications H-100, et non de la brochure Mechanical Drive fournie. Cette même source technique documente la turbine axiale à quatre étages : deux étages HP et deux étages LP. Les puissances, rendements, heat rates, vitesses LP et NOx restent référencés à la brochure Mechanical Drive. Ces deux documents ne sont pas fusionnés silencieusement.

Source constructeur complémentaire : https://power.mhi.com/randd/technical-review/pdf/index_36e.pdf

## Couplage thermodynamique V7.6.2

Le module `h100/thermodynamic_coupling.py` calcule :

- `P_comp = m_air × [h_air(T2) − h_air(T1)]` ;
- `P_HPT = m_gas_HP × [h_gas(T3_HP) − h_gas(T4_HP)]` ;
- `P_LPT = m_gas_LP × [h_gas(T4_HP) − h_gas(T5_LP)]` ;
- `P_process` reste une puissance d'absorption mesurée ou identifiée du compresseur de procédé.

Les couples sont ensuite calculés par `T = P/ω` et injectés dans les deux bilans mécaniques existants. **Les équations et l'intégrateur mécaniques de V7.6.1 ne sont pas modifiés.** Le couplage est limité au régime tournant ; il refuse le voisinage de l'arrêt car les cartes couple-vitesse de démarrage ne sont pas disponibles. Les propriétés Cp(T) génériques restent une approximation non calibrée H-100.

Le registre `config/h100_parameter_register.json` distingue les valeurs publiées, les valeurs dérivées, les approximations et les données manquantes. Les inerties, cartes OEM, températures/débits synchronisés et puissance du compresseur LNG ne sont pas inventés.
