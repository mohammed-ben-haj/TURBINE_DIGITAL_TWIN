# V7.4 — Validation physique approfondie

## Objectif

V7.4 renforce la cohérence physique, les contrôles de frontière, l'identification dynamique expérimentale et la traçabilité des paramètres. Aucun modèle IA/ML nouveau n'est introduit. Les composants 3D existants sont conservés dans `frontend_reference/`.

## 1. Compresseur et turbine

- Les puissances du compresseur et de la turbine sont recalculées indépendamment à partir des différences d'enthalpie et des débits massiques.
- Les coordonnées corrigées du compresseur sont contrôlées par rapport aux définitions utilisées dans le code.
- La capacité de Stodola est vérifiée au point de référence déclaré.
- Une option `allow_nominal_fallback=False` est maintenant disponible pour refuser explicitement un point hors domaine d'une carte mesurée. Le mode historique reste disponible pour compatibilité, mais le rapport conserve la raison du fallback.
- Le point de référence Stodola exige une provenance non vide. Une chaîne de provenance n'est toutefois pas une preuve de certification OEM.

## 2. Bilans massiques et énergétiques

- `BalanceAuditor.compute` vérifie désormais la fermeture de la répartition d'air : `m_air = m_air_comb + m_bleed`.
- L'inertie rotorique doit être finie et strictement positive ; la vitesse angulaire ne peut pas être négative.
- Les résidus massique, énergétique et dynamique sont exposés séparément.
- Le bilan de masse nominal est vérifié avec la base de configuration du projet : 32.0 kg/s d'air, 0.70 kg/s de combustible, 5 % de purge et 32.7 kg/s à la turbine.
- Les fermetures numériques restent des contrôles de cohérence du modèle. Elles ne démontrent pas l'exactitude des hypothèses de combustion, des propriétés thermodynamiques ou des cartes réelles.

## 3. Identification dynamique UCI

Le chargeur `identification/uci_bundle.py` accepte les deux archives officielles `train.zip` et `test.zip`, vérifie les identifiants d'expérience et refuse les mélanges de split.

Répartition officielle :
- Entraînement : `ex_1`, `ex_9`, `ex_20`, `ex_21`, `ex_23`, `ex_24`.
- Test indépendant : `ex_4`, `ex_22`.

Le modèle est un FOPDT classique avec une caractéristique statique quadratique :

`P_cible = a + b (u - 3) + c (u - 3)^2`

`dP/dt = (P_cible(t - délai) - P) / tau`

Ce modèle identifie exclusivement la relation commande analogique `input_voltage` → puissance électrique mesurée `el_power`. Il ne permet pas d'identifier directement le compresseur, la chambre de combustion, la turbine, le débit massique, le couple ou le rendement thermique.

La validation holdout utilise la première mesure de puissance de chaque expérience test comme condition initiale uniquement. Les autres mesures test ne participent pas à l'ajustement des paramètres.

## 4. Calibration électrique

Le pipeline produit MAE, RMSE et biais pour chaque expérience et pour le groupe test. Les résultats doivent être examinés par expérience, car les séries rectangulaires à échelons et les séries continues à rampes ne sollicitent pas les mêmes aspects dynamiques.

## 5. Fiabilité et durée de vie

- Les paramètres de calibration fluage, Paris et LCF sont contrôlés : clés requises, valeurs finies, signes et domaines élémentaires.
- Les paramètres de configuration de consommation de vie et les états d'entrée sont contrôlés contre NaN/Inf et les valeurs non physiques.
- Les lois restent indicatives tant que les certificats matière, courbes de fluage, essais LCF et essais de propagation de fissure du matériau/composant ne sont pas fournis.

## Exécution

```bash
python scripts_run_v74_physical_audit.py
python scripts_identify_uci_archives_v74.py chemin/vers/train.zip chemin/vers/test.zip
python -m pytest -q -ra
```

## État des données au moment de la livraison

Les deux archives UCI complètes n'étaient pas présentes dans le ZIP V7.3 ni dans les fichiers locaux de travail. Le pipeline d'import, de vérification du split, d'identification et de holdout est implémenté et testé sur des archives synthétiques de contrôle ; les métriques expérimentales réelles ne sont donc pas déclarées comme calculées dans cette livraison.

Les cartes OEM du compresseur et de la turbine, les mesures de pression/température/débit internes et les données d'essais matière ne sont pas fournies. Aucune calibration OEM, validation de centrale ou qualification de maintenance n'est revendiquée.

## Sources

- UCI Machine Learning Repository, *Micro Gas Turbine Electrical Energy Prediction*, DOI: 10.24432/C58S4T, licence CC BY 4.0.
- Bielski et al. (2024), *Knowledge-Guided Learning of Temporal Dynamics and its Application to Gas Turbines*, ACM e-Energy '24.
