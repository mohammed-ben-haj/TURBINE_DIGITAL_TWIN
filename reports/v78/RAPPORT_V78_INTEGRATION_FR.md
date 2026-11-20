# TURBINE DIGITAL TWIN V7.8 — Rapport d'intégration des données publiques

## 1. Résumé exécutif

V7.8 ajoute une couche d'intégration documentaire, des références de performance H-100 et des adaptateurs de données publiques. Le cœur thermodynamique, mécanique HP/LP et les équations de V7.7 sont conservés sans modification.

**Statut global : `PARTIAL_INTEGRATION`.** Les références H-100 et leurs courbes graphiques approximativement numérisées sont intégrées. Les adaptateurs logiciels pour SCADA, CO/NOx, cartes de composants, RUL, dégradation, SMART-GTPP et PIV sont ajoutés. Les nouveaux jeux de données bruts UCI CO/NOx, Mendeley 5,68 MW et DaRUS n'ont pas pu être téléchargés dans l'environnement de build, qui ne résolvait pas les hôtes externes. Les analyses correspondantes sont donc prêtes mais non exécutées sur les données source.

## 2. Intégration H-100 Mitsubishi

Le PDF officiel Mechanical Drive est conservé dans `data/public/MHI_H100/H100Mechanical_Drive_official.pdf`.

Les valeurs publiées dans la brochure mécanique sont séparées des courbes graphiques :
- 60 Hz : 107,650 kW à 3,600 rpm LP, plage publiée 2,520–3,780 rpm.
- 50 Hz : 119,900 kW à 3,000 rpm LP, plage publiée 2,100–3,150 rpm.
- Rendement thermique mécanique : 38,9 % LHV.
- Heat rate : 9,256 kJ/kWh (60 Hz), 9,266 kJ/kWh (50 Hz).
- Conditions ISO : 101,3 kPa, 15 °C, 60 % RH; puissance au bout d'arbre de turbine, gaz naturel.

Les 78 points de `h100_lp_performance_curves_digitized.csv` sont des lectures visuelles manuelles des deux graphes Output vs LP speed, aux charges 50–100 %, à 15 °C. Ils sont explicitement marqués `BROCHURE_GRAPH_DIGITIZED_APPROXIMATE`; ils ne sont pas des valeurs tabulées OEM. Leur incertitude de numérisation n'est pas fournie. L'interpolation dans `h100/reference_performance.py` refuse toute extrapolation hors du domaine du graphe.

Contrôle indicatif au nominal :
- 60 Hz, 3,600 rpm, 100 % : lecture graphique 108,0 MW contre référence tabulée 107,65 MW, écart graphique 0,35 MW.
- 50 Hz, 3,000 rpm, 100 % : lecture graphique 120,0 MW contre référence tabulée 119,9 MW, écart graphique 0,10 MW.

Ces écarts reflètent la lecture graphique approximative; ils ne sont ni une erreur de simulation ni une métrique de calibration.

La page officielle H-100 identifie aussi deux courbes typiques de correction environnementale : température d'entrée compresseur et pression barométrique. Leurs URL sont enregistrées dans `config/h100_reference.json`, mais les images n'ont pas été récupérées dans l'environnement de build. Aucun facteur numérique de correction n'est donc appliqué. L'interface retourne explicitement `NOT_EVALUATED_NO_H100_CORRECTION_TABLE` en l'absence d'une surface OEM fournie.

Les données de cycle simple sont enregistrées dans un bloc séparé (105,7 MW / 116,4 MW) et ne sont pas mélangées aux valeurs Mechanical Drive (107,65 MW / 119,9 MW).

## 3. Adaptateurs externes ajoutés

### Mendeley 5,68 MW

- Import CSV/Excel multi-feuilles sans présumer les noms de tags.
- Rapport de colonnes, types, valeurs manquantes, doublons et non-finis.
- Flags d'anomalies robustes MAD, corrélations de Spearman et régimes descriptifs par quantiles.
- L'inspection des fichiers et la cartographie sémantique des tags attendent les classeurs originaux.

### UCI CO/NOx

- Chargeur des fichiers `gt_2011.csv` à `gt_2015.csv`.
- Vérification du schéma et des valeurs numériques.
- Modèles CO et NOx distincts avec séparation chronologique 2011–2013 / 2014–2015.
- Mesures horaires agrégées; pas adaptées à l'identification des transitoires rapides HP/LP.
- Aucune métrique réelle n'est publiée dans ce build car l'archive UCI n'a pas été téléchargée.

### SMART-GTPP

- Réutilisation du holdout V7.7 déjà présent.
- Erreurs stratifiées par quartile de EP mesurée.
- Les quartiles sont descriptifs et ne constituent pas des régimes physiques certifiés.
- Résultats reproduits dans `public_data_integration.json`; ils restent spécifiques à SMART-GTPP.

### DaRUS HPC/HPT

- Adaptateur strict d'interpolation 2D sur tables normalisées, sans extrapolation.
- Inspecteur de syntaxe des fichiers `.map` pour inventorier le format brut.
- Les cartes exergy-anergy ne sont pas interprétées comme des cartes pression-rendement sans dictionnaire et vérification de leurs unités.
- Fichiers bruts non acquis dans ce build.

### NASA C-MAPSS

- Chargeur des fichiers train/test/RUL FD001–FD004.
- Benchmark RUL avec séparation par identifiant moteur, sans répartir les cycles d'un même moteur entre train et validation.
- Il s'agit d'un turbofan simulé, pas d'une calibration de durée de vie H-100.

### Strathclyde et NASA PIV

- Ajout d'un inventaire générique de fichiers pour les jeux de dégradation.
- Ajout d'un comparateur de champs de vitesse PIV/CFD sur CSV normalisé, après enregistrement spatial.
- Les données brutes ne sont pas présentes; aucun résultat de validation sur ces sources n'est déclaré.

## 4. Tentative d'acquisition des jeux de données

Le script `scripts_download_v78_public_data.py` a été exécuté pour UCI, Mendeley, DaRUS et les courbes environnementales MHI. Les requêtes ont échoué sur la résolution DNS externe dans l'environnement de build. Les erreurs sont conservées dans `reports/v78/download_attempt.json`.

Depuis une machine connectée :

```bash
python scripts_download_v78_public_data.py --source all
python scripts_run_v78_public_integration.py
```

Si l'API d'un dépôt change, le script rapporte l'échec au lieu de créer des fichiers factices.

## 5. Vérification logicielle

- `pytest`: 148 tests collectés, 147 réussis, 1 ignoré car Cantera n'est pas installé.
- `python -m compileall -q .`: réussi.
- Les fichiers du cœur physique et mécanique listés dans `software_verification.json` conservent leurs empreintes SHA-256 de la base V7.7 extraite.
- Les nouveaux tests couvrent interpolation H-100 bornée, absence de correction environnementale non sourcée, qualité SCADA, split chronologique UCI, interpolation de cartes sans extrapolation, split RUL par moteur, provenance et comparaison PIV.

## 6. Ce que V7.8 améliore et ce qu'elle ne démontre pas

Améliorations effectives : références H-100 plus exploitables, traçabilité, séparation des applications, pipeline d'ingestion SCADA, outils d'analyse des résidus, adaptateurs CO/NOx, cartes, RUL et PIV.

Non démontré : baisse de l'erreur thermodynamique H-100, calibration des rendements internes, inerties HP/LP, correction environnementale chiffrée, émissions H-100 prédites, ou RUL H-100. Ces résultats exigent les données brutes et, pour la validation H-100, des mesures synchronisées propres à cette machine.

**Conclusion : V7.8 est une intégration logicielle et documentaire partielle, pas une calibration physique H-100 supplémentaire.**
