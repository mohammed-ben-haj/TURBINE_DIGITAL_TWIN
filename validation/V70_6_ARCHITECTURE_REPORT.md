# V70.6 — Rapport de vérification logicielle

- Périmètre : restructuration architecture/configuration/intégration uniquement.
- Tests : 45 réussis, 0 échec, 1 ignoré.
- Test ignoré : dépendance Cantera absente dans l'environnement; le mode Cantera n'a donc pas été exécuté ici.
- `compileall` : réussi.
- Configuration YAML : lecture, mapping vers composants et rejet d'une efficacité hors domaine vérifiés.
- Matching réduit : convergence de fermeture interne retrouvée avec débit d'air 17.2411873561 kg/s et vitesse 6850.43678218 rpm pour le point nominal configuré.
- Audit énergétique réduit : PASS.

Les nombres ci-dessus vérifient la reproductibilité logicielle du cas réduit interne. Ils ne constituent pas une validation expérimentale ni OEM. Aucune revendication d'amélioration de précision physique n'est faite.
