# V70.8 — Limites physiques, calcul et gestion des frontières

## Corrections logicielles de cette révision

- Les cartes mesurées ne sont jamais extrapolées hors de leur enveloppe convexe.
- Hors domaine, le compresseur utilise uniquement ses paramètres nominaux déclarés et la turbine son rendement constant déclaré. Les sorties indiquent `FALLBACK_NOMINAL_NO_MAP_EXTRAPOLATION` ou `FALLBACK_CONSTANT_EFFICIENCY_NO_MAP_EXTRAPOLATION`, avec la raison. Ce repli garantit une sortie de screening, pas une prédiction validée dans ce régime.
- Un estimateur de débit de purge par orifice compressible (régime étranglé/sous-critique) est disponible dans `CoolingBleed.orifice_mass_flow`. Il exige Cd, aire, pressions, température, gamma et R mesurés/identifiés. Le modèle principal conserve le ratio fixe tant que ces données ne sont pas fournies.

## Limites non résolues — ne pas présenter comme corrigées

1. **Refroidissement** : les fractions de purge intégrées restent fixes. Le calcul d'orifice est un outil facultatif de premier ordre, non un réseau de refroidissement calibré; il ne couvre pas pertes de charge distribuées, labyrinthes, prises multiples, interactions thermiques ou géométrie des aubes.
2. **Arbre** : le modèle reste 0D rigide avec une seule inertie. Il ne prédit ni modes latéraux/torsionnels, ni paliers hydrodynamiques/Sommerfeld, ni désalignement thermique. Ces éléments exigent géométrie, masses, rigidités, amortissements, jeux et caractéristiques de paliers.
3. **Cantera** : WSR + cascade PFR est synchrone et coûteux. Ce calcul n'est pas un solveur temps réel haute fréquence. L'exécuter hors boucle rapide (supervision/validation) est requis tant qu'un surrogate ROM/ML n'a pas été entraîné et validé sur une base Cantera/mesures couvrant le domaine. Aucun surrogate non validé n'est ajouté.
4. **Modules découplés** : réseau thermique, consommation de vie et EnKF restent des modules optionnels/standalone. Ils ne sont pas couplés à un ODE d'état commun dans cette révision. Les connecter sans paramètres identifiés et données SCADA synchronisées donnerait une fausse impression de validation.
5. **NOx/CO réduit** : NOx réduit demeure indisponible; CO réduit demeure empirique non validé. Les sorties ne doivent pas être utilisées pour conformité émissions.
6. **Données machine** : aucune carte OEM, ligne de pompage validée, courbe d'étranglement, coefficient de décharge ou données de paliers n'est fabriqué. Les replis nominaux sont explicitement étiquetés.

## Utilisation conseillée

- Boucle de supervision rapide : modèle réduit uniquement après mesure de son temps d'exécution et validation du domaine; le statut reste `REDUCED_ORDER_EMPIRICAL_UNCALIBRATED`.
- Cantera : exécution asynchrone/hors boucle de contrôle, avec délai et version du mécanisme journalisés. Le caractère synchrone de l'API ne doit pas être confondu avec un fonctionnement temps réel.
- Ne jamais utiliser les replis map, les modèles de durée de vie non calibrés ou l'évaluateur FMEA comme protection machine ou fonction SIL.

## Validation nécessaire avant couplage

- Cartes OEM + points d'essai distincts, y compris bord de domaine, étranglement et proximité de pompage.
- Débits de purge mesurés par prise et paramètres d'orifice identifiés.
- Géométrie rotor/arbre/paliers et essais modaux/vibratoires.
- Mesures SCADA horodatées, températures métal, contraintes matériau et historiques de démarrages pour l'identification thermique/durée de vie/EnKF.
- Benchmark Cantera sur le matériel cible et dataset indépendant pour entraîner puis valider un surrogate.
