# Architecture et provenance

## Identité du livrable

La version de dépôt livrée est **7.8-REV6**. Certains identifiants historiques restent présents dans les noms de classes, méthodes et constantes Python lorsqu’ils constituent une API interne déjà utilisée ou décrivent explicitement une corrélation physique (par exemple le jeu de propriétés réduites). Ils ne désignent pas des copies de versions concurrentes du dépôt. Les dossiers, scripts, audits et rapports d’anciennes livraisons ont été retirés.

## Couches logicielles

- `core/` : chargement/validation de configuration, orchestration du modèle et contrôles numériques.
- `physics/` : thermodynamique, combustion, compresseur, turbine, refroidissement et arbre mécanique.
- `h100/` : représentation mécanique HP/LP, couplage enthalpique et ingestion SCADA avec traçabilité de provenance.
- `calibration/` et `identification/` : ajustement de paramètres, cartes de composants et identification entrée/sortie.
- `validation/` : bilans de composants, validation multivariée, validation SCADA indépendante et contrôles de qualité.
- `diagnostics/`, `reliability/`, `materials/`, `safety/` : surveillance, screening de fiabilité, durabilité et analyses orientées sécurité.
- `visualization_3d/` : visualisation web locale et utilitaire d’export glTF/GLB.
- `cad_rev6/` : reconstruction CAO paramétrique et nomenclature de composants.

## Provenance et séparation des données

Les valeurs publiées H-100 sont distinguées des valeurs estimées, dérivées ou fournies par l’utilisateur. Les courbes numérisées depuis des graphiques constructeur sont identifiées comme approximatives. Les données SMART-GTPP, UCI Micro Gas Turbine, C-MAPSS ou autres jeux indépendants servent uniquement à tester des méthodes sur leurs machines d’origine ; aucun coefficient, rendement, inertie ou constante de temps ne doit être transféré à H-100 sans justification physique et campagne de validation dédiée.

## Politique de validation

Les niveaux de preuve sont distincts :

1. validité des entrées et domaines numériques ;
2. tests unitaires et tests de limites ;
3. bilans/identités internes ;
4. calibration sur des données d’entraînement identifiées ;
5. évaluation sur un holdout indépendant ;
6. comparaison aux cartes OEM et à des mesures H-100 synchronisées.

Un test réussi ou une identité interne vérifiée ne prouve pas l’exactitude d’un modèle physique. Toute validation expérimentale doit documenter les unités, capteurs, incertitudes, synchronisation, conditions opératoires et séparation train/holdout.

## Interfaces et sûreté

La visualisation utilise un pont d’état JSON en lecture seule, lié au serveur local. Il ne constitue pas un canal de commande. Le logiciel n’est pas un système de contrôle industriel et n’est pas certifié SIL. Les hypothèses et limites physiques doivent rester visibles dans les sorties du modèle.
