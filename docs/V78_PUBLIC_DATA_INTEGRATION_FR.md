# V7.8 — Intégration des références H-100 et des sources publiques

## Décision d'ingénierie

La version ajoute des interfaces et des outils d'analyse indépendants. Elle ne
fusionne pas les jeux de données de machines différentes dans un modèle unique.
La séparation machine/source est une contrainte d'architecture.

## A. H-100 — référence constructeur

Le PDF MHI `data/public/MHI_H100/H100Mechanical_Drive_official.pdf` est conservé
avec le projet. Les valeurs tabulées publiées (puissance, vitesse LP, rendement,
heat rate, NOx et conditions ISO) restent la référence exacte dans le registre
H-100 existant. La brochure décrit aussi le compresseur axial 17 étages, les
10 canisters reverse-flow, les turbines HP/LP à deux étages chacune et le
refroidissement indiqué.

Les courbes Output vs LP speed aux charges 50–100 % et à 15 °C ont été lues
visuellement depuis le graphique PDF et stockées dans
`data/public/MHI_H100/h100_lp_performance_curves_digitized.csv`. Ces points sont
marqués `BROCHURE_GRAPH_DIGITIZED_APPROXIMATE`. Ils ne sont pas des valeurs
OEM tabulées, la précision de lecture n'est pas certifiée, et ils ne sont pas
utilisés pour réajuster le cœur thermodynamique. Le module
`h100/reference_performance.py` interpole seulement à l'intérieur du domaine
publié et refuse l'extrapolation.

La brochure consultée montre les courbes à 15 °C mais ne fournit pas dans ce
PDF une surface numérique complète de correction température/pression. Le
module de correction accepte une table OEM explicite; sans cette table il
retourne `NOT_EVALUATED_NO_H100_CORRECTION_TABLE`.

## B. Mendeley 5,68 MW — SCADA indépendant

La source version 3 est une turbine indépendante de 5,68 MW (Ota, Nigeria),
avec données brutes/filtrées et paramètres associés à la puissance, décrits
comme 50 features. Le classeur n'est pas disponible dans l'environnement de
construction (DNS indisponible). Les outils d'inspection de feuilles, colonnes,
valeurs manquantes, doublons, valeurs non finies, corrélations et valeurs
atypiques sont ajoutés. Aucun nom de tag ni unité n'est présumé.

## C. UCI CO/NOx

L'adaptateur prend en charge les cinq fichiers annuels `gt_2011.csv` à
`gt_2015.csv`. Le protocole est chronologique : 2011–2013 pour l'ajustement,
2014–2015 pour le test indépendant. Il prévoit des modèles séparés CO et NOx.
Le jeu UCI agrège les observations par heure; il ne peut donc pas valider les
transitoires rapides ni les dynamiques HP/LP. Les métriques ne seront calculées
qu'après téléchargement des fichiers bruts.

## D. DaRUS HPC/HPT

Le registre conserve l'identité du jeu DaRUS (turbofan core, pas H-100). Un
inspecteur de syntaxe `.map` est fourni. L'interpolation 2D n'accepte que des
fichiers normalisés avec noms de colonnes et unités explicitement vérifiés.
Les fichiers exergy-anergy bruts ne sont pas renommés en pression-rendement et
ne sont pas convertis sans examen de leur format et de leur définition.

## E. NASA C-MAPSS, Strathclyde et PIV

C-MAPSS dispose d'un chargeur de fichiers NASA et d'un benchmark RUL avec
séparation par identifiant moteur, sans mélange de cycles d'un même moteur
entre apprentissage et test. Les données C-MAPSS ne sont pas une calibration de
vie H-100. Strathclyde et NASA PIV sont inscrits au registre de provenance;
leurs données brutes n'étaient pas présentes au moment du build. Les méthodes
ne sont pas déclarées validées sur ces sources tant que les fichiers exacts
n'ont pas été acquis et inspectés.

## F. SMART-GTPP

La base existante est conservée. Un outil de stratification de l'erreur par
quartile de sortie est ajouté. Les quartiles sont descriptifs et ne sont pas
présentés comme des régimes physiques certifiés.

## Téléchargement et reproduction

```bash
python scripts_download_v78_public_data.py --source all
python scripts_run_v78_public_integration.py
python -m pytest -q -ra
```

L'environnement de construction ne disposait pas d'accès DNS sortant; les
sources UCI CO/NOx, Mendeley et DaRUS n'ont donc pas été téléchargées. Le script
les récupère depuis leurs dépôts officiels dans un environnement connecté.

## Statut

`PARTIAL_INTEGRATION`. Le référencement H-100, la numérisation approximative
des courbes et les adaptateurs logiciels sont intégrés. Les analyses de données
Mendeley/UCI/DaRUS/C-MAPSS/Strathclyde/PIV attendent les fichiers bruts et leur
contrôle. Le cœur thermodynamique et mécanique V7.7 n'a pas été modifié.

## Complément — courbes environnementales MHI officielles

La page produit officielle H-100 expose deux graphiques typiques : effet de la
température d'entrée compresseur et effet de la pression barométrique. Les URLs
sont enregistrées dans `config/h100_reference.json` et dans le registre de
sources. Les images n'ont pas pu être récupérées pendant ce build (résolution
DNS indisponible). Il n'y a donc pas de facteur de correction numérique ajouté.
Une fois les images acquises, les courbes devront être numérisées avec les axes,
les unités, la variante et le type d'application identifiés avant utilisation.

La page MHI distingue aussi les performances en cycle simple (105,7 MW / 116,4
MW, 60/50 Hz) des performances en entraînement mécanique (107,65 MW / 119,9
MW). Ces deux applications sont enregistrées séparément; aucune comparaison
ou interpolation ne mélange leurs puissances.

## Validation aérodynamique PIV

`flow_validation/piv_validation.py` compare des champs de vitesse PIV/CFD déjà
spatialement enregistrés dans un CSV normalisé. Il exige les coordonnées et les
composantes de vitesse mesurées/modélisées. Ce n'est pas un processeur d'images
PIV et il ne valide pas le compresseur H-100 sans données et géométrie propres.
