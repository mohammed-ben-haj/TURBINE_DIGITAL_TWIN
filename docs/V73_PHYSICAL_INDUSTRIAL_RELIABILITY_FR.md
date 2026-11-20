# TURBINE DIGITAL TWIN V7.3 — Fiabilité physique et industrielle

## Objectif de version

V7.3 consolide la V7.2 autour de la cohérence physique, de la qualité des entrées, de l'identification expérimentale entrée-sortie et de la traçabilité. Aucun modèle d'IA n'est ajouté au solveur physique. Les outils ML hérités des versions précédentes restent présents dans l'archive historique, mais ne sont ni requis ni utilisés par les nouveaux contrôles V7.3.

## Changements implémentés

### 1. Audit des équations et hypothèses
- Contrôle numérique indépendant des identités `dh/dT = Cp(T)` et `ds/dT = Cp(T)/T`.
- Vérification de la positivité de Cp, de `gamma > 1`, de la monotonie de l'enthalpie et de l'inversion enthalpique.
- Vérification des inversions isentropiques pour les conventions compression (air) et détente (gaz).
- Les résultats portent sur la cohérence d'implémentation des corrélations existantes, pas sur leur exactitude pour une composition réelle.

### 2–3. Identification dynamique et calibration électrique
- Ajout d'un import/audit strict du format UCI `ensemble, experience, time, input_voltage, el_power`.
- Les données sources sont conservées dans leur ordre d'origine. Les séquences temporelles décroissantes, non monotones et les doublons temporels sont signalés ; aucun tri silencieux n'est appliqué.
- Ajout d'une identification classique FOPDT (premier ordre + retard) avec loi statique quadratique, par moindres carrés non linéaires. Ce n'est pas de l'IA/ML.
- L'identification utilise uniquement les lignes `ensemble=train`. Les expériences test ne sont jamais utilisées. Une chronologie d'entraînement non strictement croissante provoque un arrêt explicite plutôt qu'un réordonnancement automatique.
- La relation identifiée est limitée à la commande `input_voltage` et à la puissance `el_power`. Le dataset ne fournit pas les mesures internes nécessaires pour identifier les cartes compresseur/turbine ou les bilans thermodynamiques.
- Le fit sur les vraies données n'a pas été exécuté car les CSV UCI bruts ne sont pas présents dans l'archive V7.2.

### 4–5. Bilans et validation multi-régimes
- Les outils V7.2 de résidus de bilan, de validation holdout et de campagnes de régimes synthétiques sont conservés.
- Une fermeture numérique interne n'est pas une validation expérimentale. Les campagnes synthétiques ne sont pas des essais de turbine.
- Les expériences test UCI `ex_4` et `ex_22` doivent rester hors de la calibration et des choix de modèle jusqu'à l'évaluation finale.

### 6–8. Fiabilité, surveillance et traçabilité
- Les diagnostics statistiques et résidus restent explicitement des outils de dépistage, pas des alarmes industrielles.
- Durées de vie, paramètres matériaux, cartes analytiques et points de référence démonstratifs restent non qualifiés sans données OEM ou essais.
- Les validations exigent une provenance de paramètres, des incertitudes et un jeu de test indépendant.

## Corrections de robustesse des entrées

- `MechanicalShaft` rejette désormais les paramètres de configuration non finis.
- Le bilan de couple rejette une vitesse angulaire négative au lieu de la rabattre silencieusement à zéro.
- Le compresseur rejette les paramètres et états non finis avant calcul.
- La turbine rejette les paramètres de référence non finis.

## Rapports et commandes

Audit des propriétés thermodynamiques :

```bash
python scripts_run_v73_physical_audit.py
```

Audit d'un CSV UCI :

```bash
python scripts_audit_microturbine_uci.py chemin/vers/fichier.csv
```

Identification dynamique classique (ensemble d'entraînement uniquement) :

```bash
python scripts_identify_uci_fopdt.py chemin/vers/fichier.csv
```

Tests :

```bash
python -m compileall -q .
python -m pytest -q
```

## Limites et statut

- Les corrélations Cp(T) sont cohérentes numériquement avec leurs primitives intégrées ; leur précision réelle dépend de la composition et de l'enveloppe de fonctionnement.
- La carte analytique compresseur, les rendements nominaux, le point Stodola par défaut, les paramètres de refroidissement et de durée de vie restent démonstratifs ou non calibrés.
- Le dataset UCI ne valide que le comportement commande–puissance électrique. Il ne valide pas les composants internes.
- La validation OEM/centrale, la qualification SIL et l'utilisation pour commande/protection ne sont pas revendiquées.

## Interface 3D existante

Un HTML 3D autonome disponible séparément est archivé sans modification dans `frontend_reference/`. Il s'agit d'une référence d'interface V10, pas d'une intégration backend : aucune communication entre la page et le moteur Python V7.3 n'est revendiquée.
