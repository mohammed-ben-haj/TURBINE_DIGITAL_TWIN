# Calibration sur données publiques — périmètre et limites

Les données publiques intégrées servent à vérifier des méthodes de traitement, de régression et d’identification sur les machines auxquelles elles se rapportent. Elles ne constituent pas des mesures H-100.

## SMART-GTPP

Le CSV attribué est `data/public/SMART-GTPP/GTPP-DATASET.csv`. Il permet un benchmark de prédiction de la variable EP. L’absence de dictionnaire complet des unités/tags et d’horodatage interdit d’interpréter directement les prédictions comme des états thermodynamiques H-100 ou comme une validation temporelle.

## UCI Micro Gas Turbine

Les archives officielles et le fichier combiné sont sous `data/public/UCI_Micro_Gas_Turbine/`. Les fonctions d’identification représentent uniquement la relation empirique entre tension de commande et puissance électrique, avec les expériences de test séparées de l’ajustement.

## Autres sources

Les adaptateurs SCADA, CO/NOx, cartes tabulaires et C-MAPSS servent à tester des traitements sur des données indépendantes. Leurs paramètres ne sont pas transférables à la H-100.

## Reproduction

```bash
python calibrate_smart_gtpp.py data/public/SMART-GTPP/GTPP-DATASET.csv
python evaluate_uci_holdout.py data/public/UCI_Micro_Gas_Turbine/combined_train_test.csv
python identify_uci_archives.py data/public/UCI_Micro_Gas_Turbine/train.zip data/public/UCI_Micro_Gas_Turbine/test.zip
```

Les scripts écrivent leurs résultats sous `reports/`. Les rapports générés sont des résultats d’exécution ; aucun ancien état de validation n’est livré dans le dépôt nettoyé.
