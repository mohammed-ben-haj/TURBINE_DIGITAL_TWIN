# Exécution du plan d'évolution — V7.6.2 H-100

## Résultat général

V7.6.2 ajoute un couplage réduit entre les états thermodynamiques de stations et les deux arbres HP/LP, un registre de provenance, un adaptateur CSV SCADA en lecture seule, un outil de validation indépendante et un pont de télémétrie vers le frontend 3D conservé. Il s'agit d'une version de référence d'ingénierie, pas d'un jumeau H-100 calibré sur site.

## 1. Fiabiliser V7.6.1 — réalisé

- Ajout de la vitesse nominale HP 4 580 rpm issue du MHI Technical Review Vol.54 No.3 (2017), en la distinguant explicitement de la brochure Mechanical Drive.
- Ajout de l'architecture turbine 4 étages : 2 HP + 2 LP, issue de la même revue technique.
- Conservation des ratings Mechanical Drive, conditions ISO et base de puissance au bout d'arbre.
- Conservation des équations HP/LP de V7.6.1 et de leur intégrateur.
- Registre des paramètres et unités : `config/h100_parameter_register.json`.

## 2. Couplage thermodynamique HP/LP — réalisé au niveau réduit

Le nouveau module `h100/thermodynamic_coupling.py` transforme les températures de stations et débits massiques en puissances de compresseur, turbine HP et turbine LP, puis en couples HP/LP. La puissance absorbée par le compresseur LNG doit provenir d'une mesure ou d'un modèle de compresseur identifié.

Ce couplage n'est pas encore un modèle aérodynamique OEM à étages : il n'a pas de cartes de compresseur/turbines, de pertes inter-étages calibrées, de modèle détaillé de refroidissement/mélange ni de loi de commande. Les débits HP et LP sont des entrées distinctes afin de ne pas supposer arbitrairement qu'ils sont identiques.

## 3. Identifier les paramètres manquants — réalisé comme registre et contrat de données

Chaque entrée du point de fonctionnement doit porter une provenance `MEASURED`, `OEM_PUBLISHED`, `DERIVED` ou `ESTIMATED`. Les valeurs inconnues restent dans le registre avec le statut `MISSING`. Les inerties HP/LP restent obligatoires à l'instanciation.

## 4. Valider les résultats — infrastructure prête, validation réelle non réalisée

Commande :

```bash
python scripts_validate_h100_holdout.py train.csv holdout.csv \
  --variant 60HZ_3600RPM \
  --hp-inertia-kg-m2 <inertie_HP> \
  --lp-inertia-kg-m2 <inertie_LP>
```

Le validateur exige deux fichiers distincts, sans recouvrement canonique, un holdout chronologiquement postérieur, des horodatages synchronisés et des vitesses mesurées HP/LP. Il calcule des erreurs de prédiction à un pas, sans ajuster les paramètres. Il ne peut pas être exécuté scientifiquement sur des données constructeur de brochure ou sur le CSV modèle vide fourni comme gabarit. Aucun résultat expérimental n'est revendiqué à ce stade.

## 5. SCADA et 3D — interface lecture seule réalisée, raccordement site en attente

- `h100/scada_adapter.py` lit un CSV SCADA horodaté avec unités SI et provenance par variable.
- `scripts_run_h100_scada.py` calcule les états HP/LP et écrit `reports/h100/latest_state.json`.
- `scripts_serve_h100_3d.py` sert le frontend et expose `/api/h100/state` sur `127.0.0.1` uniquement.
- En mode télémétrie, le frontend arrête son ancien solveur de démonstration RK4 et affiche les états reçus. Les variables non disponibles (NOx, marge de pompage, santé, températures métal, etc.) sont affichées `n.d.` plutôt que calculées par les anciennes formules.

Le corps 3D d'origine est conservé. Il s'agit toutefois d'un corps de référence préexistant, pas d'une géométrie constructeur H-100 vérifiée. L'animation actuelle du rotor visible suit la vitesse LP ; il n'existe pas encore de rotor HP indépendant animé dans ce corps. La connexion réelle à un historien SCADA, OPC-UA ou MQTT reste à établir avec les paramètres d'accès et le dictionnaire de tags du site. Aucun accès écriture ni commande turbine n'est implémenté.

### Exécution locale

```bash
python scripts_run_h100_scada.py measurements.csv \
  --variant 60HZ_3600RPM \
  --hp-inertia-kg-m2 <inertie_HP> \
  --lp-inertia-kg-m2 <inertie_LP> \
  --initial-hp-rpm <vitesse_HP_initiale> \
  --initial-lp-rpm <vitesse_LP_initiale> \
  --output reports/h100/latest_state.json

python scripts_serve_h100_3d.py --port 8765 \
  --state reports/h100/latest_state.json
```

Ouvrir ensuite `http://127.0.0.1:8765/`. Le fichier de mesures doit respecter `templates/h100/h100_scada_measurements_template.csv`.

## Limites et données nécessaires pour V7.7

1. Inerties rotor HP/LP confirmées constructeur ou essais d'identification.
2. Cartes compresseur axial, turbine HP, turbine LP et compresseur de procédé.
3. Débits, pressions et températures synchronisés aux stations, composition et LHV réels du gaz, débits de refroidissement et de purge.
4. Couple ou puissance du compresseur LNG, plus loi de charge.
5. Données SCADA H-100 avec dictionnaire de tags, unités, qualité et horodatage.
6. Jeu de validation indépendant, non utilisé pour calibrer.
7. Modèle de démarrage et limites HP/LP approuvées avant toute étude transitoire de démarrage.

**Conclusion :** l'évolution logicielle et le couplage thermodynamique réduit sont implémentés et testables. La fidélité prédictive H-100, la validation indépendante et la connexion à un SCADA industriel restent conditionnées par les données et paramètres réels manquants.
