# V7.6.3 — campagne de calibration sur jeux publics (recherche)

## Statut et portée

Cette campagne exploite deux jeux de données indépendants : SMART-GTPP et UCI Micro Gas Turbine. Elle ajoute des résultats reproductibles de régression et d'identification dynamique **sur les machines des jeux de données**, sans prétendre calibrer la H-100 Mitsubishi. Les deux jeux ne sont jamais fusionnés dans un même modèle.

## 1. SMART-GTPP — modèle de puissance électrique EP

Source : Ameen & Hamarash, *SMART-GTPP Dataset*, Mendeley Data, version 1, DOI 10.17632/6sk3mhm7hb.1, licence CC BY 4.0. La page du dépôt décrit 7 893 observations de 2019 à 2023, huit entrées et EP comme puissance électrique active en MW. Le CSV fourni contient les champs AT, AP, DF, CH, GP, CPR, CPD, TTXM et EP.

Audit du CSV :
- 7 893 lignes brutes ; 7 doublons exacts retirés ; 7 886 lignes utilisées.
- Aucun champ manquant ou non fini.
- Aucun horodatage.
- La définition et les unités des champs autres que EP, les stations de mesure et les bases de pression ne sont pas entièrement documentées dans le CSV fourni. Elles restent à confirmer auprès du dictionnaire original.

Protocole : séparation aléatoire IID 75/25 (seed 42). La sélection du modèle est faite uniquement par validation croisée 3-fold sur le train. Le holdout externe est évalué une seule fois. Modèles comparés : Ridge standardisé, ExtraTrees, Random Forest et HistGradientBoosting.

Résultat : ExtraTrees sélectionné par CV (RMSE CV moyen 1.1463 unité EP). Sur le holdout aléatoire de 1 972 points : MAE 0.7943, RMSE 1.0631, R² 0.9710. Baseline moyenne : RMSE 6.2441.

Interprétation : bon benchmark prédictif de EP à l'intérieur de ce jeu de données. Ce score ne prouve ni causalité, ni exactitude thermodynamique, ni performance temporelle, ni transfert à une autre turbine. L'absence de timestamp empêche un split chronologique et une analyse de dégradation. Les unités des variables explicatives non confirmées interdisent d'utiliser ces valeurs pour ajuster directement des rendements, débits ou pertes physiques H-100.

Fichiers : `data/public/SMART-GTPP/GTPP-DATASET.csv`, `reports/public_data_calibration/SMART-GTPP/`.

Reproduction :

```bash
python scripts_calibrate_smart_gtpp.py data/public/SMART-GTPP/GTPP-DATASET.csv
```

## 2. UCI Micro Gas Turbine — identification dynamique entrée/sortie

Source : Bielski et al., *Micro Gas Turbine Electrical Energy Prediction*, UCI Machine Learning Repository, DOI 10.24432/C58S4T, licence CC BY 4.0. La machine est une microturbine commerciale de 3 kW. Les variables sont `time` (s), `input_voltage` (V) et `el_power` (W). UCI décrit huit expériences et recommande les expériences 1, 9, 20, 21, 23, 24 pour l'entraînement et 4, 22 pour le test.

Les six expériences officielles d'entraînement (52 940 échantillons) servent à ajuster un modèle FOPDT à gain statique quadratique. Les expériences 4 et 22 (18 285 échantillons) restent hors calibration.

Paramètres identifiés sur train :
- Puissance statique à 3 V : 1 107.67 W.
- Gain linéaire : 292.28 W/V.
- Gain quadratique : 0.478 W/V².
- Constante de temps : 143.05 s.
- Retard pur : 27.90 s, proche de la borne d'ajustement de 30 s : ce paramètre doit être ré-identifié et soumis à une analyse de sensibilité avant toute interprétation physique.

Train : MAE 125.67 W, RMSE 171.45 W, R² 0.9438.
Test indépendant : MAE 224.55 W, RMSE 322.33 W, R² 0.8411.
- Expérience 4 : RMSE 174.39 W, R² 0.9548.
- Expérience 22 : RMSE 434.38 W, R² 0.7015.

Le modèle dynamique améliore fortement le RMSE sur l'expérience 4 par rapport à la carte statique seule (468.16 W), mais pas sur l'expérience 22 (FOPDT 434.38 W contre statique 207.63 W). La généralisation inter-expériences est donc insuffisamment robuste. Les performances doivent être améliorées avant de considérer ce modèle comme une identification dynamique satisfaisante.

Portée stricte : relation commande électrique → puissance électrique d'une microturbine de 3 kW. Aucun paramètre n'est transféré à la H-100 et aucune conclusion sur ses arbres HP/LP, son compresseur, sa combustion ou son rendement n'est tirée de ces données.

Reproduction :

```bash
python scripts_evaluate_uci_fopdt_holdout.py data/public/UCI_Micro_Gas_Turbine/combined_train_test.csv
```

## 3. Ban Shan — étude publiée, données brutes non incluses

Guan et al., *Multidimensional analysis and performance prediction of heavy-duty gas turbine based on actual operational data*, Applied Thermal Engineering 234 (2023), 121280, DOI 10.1016/j.applthermaleng.2023.121280. L'étude décrit 288 039 enregistrements de juin 2019 à juin 2021 d'une GE 9FA de la centrale de Hangzhou Ban Shan, à vitesse supérieure à 2 950 rpm. La machine décrite possède un compresseur axial à 18 étages et une turbine à trois étages.

Le jeu brut n'a pas été obtenu dans les fichiers fournis et aucun CSV n'est inclus dans cette campagne. Il ne faut donc pas déclarer une calibration Ban Shan effectuée. Cette machine est une GE 9FA, distincte de la Mitsubishi H-100 : ses paramètres ne sont pas transférables tels quels.

## 4. Conclusions de calibration

| Sous-système / objectif | Donnée utilisée | Résultat | Statut |
|---|---|---|---|
| Surrogate puissance EP | SMART-GTPP | RMSE holdout 1.0631, R² 0.9710 | Benchmark IID du dataset uniquement |
| Dynamique commande → puissance | UCI microturbine | RMSE test 322.33 W, R² 0.8411 | Généralisation inégale, à améliorer |
| Dégradation / performance Ban Shan | Article uniquement | Pas de fichier brut | Non calibré |
| Thermodynamique H-100 | Aucune mesure H-100 | Aucun paramètre H-100 ajusté | Non calibré |
| Arbres HP/LP H-100 | Aucune mesure d'inertie/couple H-100 | Aucun paramètre H-100 ajusté | Non calibré |

## 5. Conditions avant calibration physique H-100

Il faut obtenir au minimum les unités et le dictionnaire de tags complets, les stations de pression/température, les débits d'air et de combustible, les vitesses HP/LP, la puissance/couple du compresseur entraîné, les inerties, les propriétés du combustible, et des données synchronisées couvrant plusieurs régimes. Une période ou campagne indépendante doit être réservée au test final.

Les modèles de cette campagne sont des outils de recherche hors ligne. Ils ne doivent pas être utilisés pour la commande, la protection, le diagnostic de sécurité ou l'exploitation d'une turbine.
