# V7.2 — état réel des sept objectifs

| Objectif | Implémentation livrée | Validation réelle | État |
|---|---|---|---|
| 1. Référence thermodynamique | Comparateur Cp/h air NASA-7 200–1000 K | Référence idéale, pas propriétés OEM/gaz brûlés | Contrôle de cohérence réalisé |
| 2. Cartes compresseur/turbine | Chargeur CSV, interpolation bornée, holdout existant, gabarits | Cartes OEM/essais absentes | En attente de données |
| 3. Bilans indépendants | Calculateur de résidus massiques/énergétiques | CSV d'essais indépendants absent | Outil prêt, essai en attente |
| 4. Multi-régimes | Campagne numérique existante + métriques par régime | SMART-GTPP non horodaté, pas d'essais régime | Screening seulement |
| 5. Incertitudes | Monte-Carlo et registre de budget | Certificats et distributions capteurs absents | Méthodes prêtes, budget à renseigner |
| 6. Sensibilité/robustesse | Sensibilité locale centrale + propagation incertitude | Domaines OEM et corrélations non fournis | Analyse locale prête |
| 7. Traçabilité | Registre par composant, hash SHA-256 | Revue/approbation humaine absente | Traçabilité initialisée |

Les éléments non disponibles n'ont pas été remplacés par des valeurs fictives. Le statut global reste `NOT_INDUSTRIALLY_QUALIFIED`.
