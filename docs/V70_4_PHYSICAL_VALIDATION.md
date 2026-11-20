# V70.4 — Validation physique et calibration réelle

## Périmètre strict

V70.4 ne change pas l'architecture physique V70 et n'ajoute aucun module d'interface, SCADA, visualisation ou fonction décorative. Les changements sont limités aux contrôles de bilans, à la traçabilité de calibration et à la validation hors ajustement.

## 1. Contrôles exécutés à chaque simulation

- **Masse** : comparaison indépendante de `m_air + m_fuel` à `m_gas`.
- **Arbre** : comparaison de la puissance nette disponible à la demande électrique et à la variation discrète de l'énergie cinétique `0.5 J (omega_next² - omega²) / dt`. Cette estimation utilise la vitesse effectivement calculée, et non une simple recopie du résidu interne du couple.
- **Énergie composants** : en mode réduit uniquement, résidus séparés du compresseur, de la chambre et de la turbine avec les corrélations V70. Ils restent des diagnostics, car le modèle réduit de combustion et les propriétés ne sont pas identifiés expérimentalement.
- **Cantera** : les résidus énergie avec propriétés réduites sont volontairement non calculés en mode Cantera. Il faut fermer les bilans avec les enthalpies et compositions Cantera sur une frontière cohérente.

Les tolérances de masse et d'arbre sont des seuils numériques de contrôle logiciel, pas des tolérances OEM. Un statut `PASS` signifie uniquement que les équations implantées ferment dans les tolérances choisies.

## 2. Calibration turbine — Stodola

Commande :

```bash
python scripts_validate_stodola_holdout.py chemin/mesures_turbine.csv --holdout 0.20 --seed 2026
```

Colonnes requises : `mass_flow_kg_s,t3_k,p3_pa,p4_pa`.

Le script exige au moins cinq points, vérifie toutes les valeurs, réserve au moins 20 % des observations, ajuste le coefficient uniquement sur le sous-ensemble d'apprentissage et calcule RMSE, biais et erreur absolue maximale uniquement sur le holdout. Le coefficient de fit n'est pas automatiquement accepté : les critères d'acceptation doivent être fixés avant le test en fonction de l'incertitude instrumentale et du domaine d'utilisation.

Pour une campagne temporelle, ne pas répartir aléatoirement des points voisins entre train et holdout : réserver plutôt une campagne, un jour d'essai ou une plage de charge complète.

## 3. Cartes compresseur et turbine

Les cartes CSV sont évaluées sans extrapolation hors de l'enveloppe convexe des données. La présence d'un fichier CSV ne suffit pas à prouver sa qualité : les données doivent identifier la machine, les instruments, les conditions ambiantes, les corrections de débit/vitesse, la répétabilité et l'incertitude. La marge de pompage demeure indisponible sans ligne de pompage mesurée et documentée.

## 4. Matériaux

Les ajustements Larson–Miller, Manson–Coffin et Paris doivent être faits sur des essais traçables correspondant exactement à la nuance, au traitement, à l'orientation et à l'environnement concernés. Les données d'un alliage ne doivent pas être transférées à un autre. Les templates livrés sont vides.

## 5. Combustion

Le modèle Cantera GRI-Mech 3.0 est un réseau CRN WSR + cascade CSTR/PFR, pas une CFD. La livraison doit être exécutée dans un environnement avec Cantera installé. Il faut documenter la convergence du nombre de cellules, les bilans élémentaires, les incertitudes et la validité du mécanisme à la pression/température du cas réel.

## 6. État réel de cette livraison

- Tests logiciels : rapport `validation/TEST_REPORT.txt`.
- Démonstration réduite : `validation/demo_v70_4_reduced_matching.json`.
- Données OEM/essais réelles fournies : **aucune**.
- Calibration physique réelle effectuée : **non**, faute de données réelles.
- Validation expérimentale indépendante : **non réalisée**.
- Qualification industrielle/SIL : **non revendiquée**.

V70.4 fournit donc une base de validation plus rigoureuse et des outils de calibration, mais le statut ne peut devenir « calibré » qu'après insertion des mesures réelles et réussite d'une validation indépendante.
