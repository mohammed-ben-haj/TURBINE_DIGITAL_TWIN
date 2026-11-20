# V7.6.4 — Dossier d'assurance technique

## Statut

Prototype de recherche. Aucune qualification industrielle ni validation expérimentale H-100 n'est revendiquée.

## Réalisé dans cette version

- Outil de fermeture massique conditionnel : aucun débit manquant n'est supposé nul.
- Audit qualité de télémétrie : champs manquants, valeurs numériques invalides, horodatages dupliqués ou désordonnés.
- Propagation Monte Carlo reproductible des incertitudes fournies par l'utilisateur.
- Conservation du couplage thermodynamique réduit et du modèle mécanique HP/LP existants.

## Limites non levées faute de données

- Cartes OEM compresseur/turbines et caractéristiques de refroidissement.
- Inerties et lois de couple de démarrage OEM.
- Mesures SCADA H-100 synchronisées.
- Puissances et cartes du compresseur de procédé.
- Validation H-100 indépendante et historique de maintenance/matériaux.

## Interprétation des jeux publics

SMART-GTPP et UCI restent des machines distinctes. Leurs résultats servent à vérifier des méthodes sur leurs domaines respectifs, pas à identifier les paramètres H-100.

## Reproductibilité

Exécuter `python -m pytest -q -ra` puis `python scripts_run_v764_assurance.py`.
Le JSON associé contient le statut machine et les limites déclarées.
