# Rapport de nettoyage

## Résultat

La distribution a été ramenée à un seul projet racine `TURBINE_DIGITAL_TWIN_CLEAN/`, sans dépôt Git imbriqué, sans double dossier de projet et sans copie de visualisation HTML redondante.

## Suppressions

- Rapports d’audits, validations et campagnes historiques (dossiers V72–V78 et rapports intermédiaires).
- Tests qui importaient des modules historiques absents ou testaient des fichiers 3D non inclus dans l’archive.
- Références et scripts de génération de rapports propres aux versions retirées.
- Copies dupliquées du jeu SMART-GTPP et de l’archive d’origine.
- Ancien dossier `simulation html/`, identique au fichier HTML conservé.
- Dépôt `.git` embarqué, dont l’historique ne représentait pas l’état réel des fichiers livrés.

## Conservations et corrections

- Code des modèles physiques, du noyau, de H-100, de calibration, d’identification, de validation et de diagnostics.
- Tests logiciels actifs renommés selon leur sujet, sans étiquette de version historique.
- Fonction de fermeture des débits, contrôle de télémétrie et propagation d’incertitude déplacés de l’ancien paquet versionné vers `validation/` ; import H-100 corrigé.
- Lecteur CSV UCI déplacé vers `identification/` afin de conserver les outils FOPDT indépendamment de l’ancien paquet de validation.
- Scripts racine renommés en commandes explicites ; chemins de rapports redirigés vers `reports/`.
- Serveur 3D corrigé pour servir le fichier HTML réellement présent dans l’archive.
- Documentation réécrite pour ne décrire que les composants effectivement livrés.

## Vérifications effectuées

- Compilation Python : réussie.
- Suite logicielle principale : **129 réussis, 1 ignoré** (Cantera absent de l’environnement de contrôle).
- Suite de métadonnées CAO : **2 réussis, 5 ignorés** car les STEP ne sont pas distribués dans l’archive.
- Aides CLI des commandes principales : réussies.
- Exécution du noyau thermodynamique en mode réduit : réussie, sortie identifiée `7.8-REV6`.
- Serveur 3D local : page servie en HTTP 200 ; endpoint SCADA sans snapshot en HTTP 503, comme attendu.
- Recherche de références aux scripts et paquets historiques supprimés : aucune référence résiduelle trouvée.

## Limites connues

Les fichiers STEP et le GLB ne sont pas inclus dans l’archive d’origine ; les cinq contrôles de présence et de géométrie STEP sont donc ignorés jusqu’à génération des géométries. La page web distribuée est la visualisation procédurale disponible ; l’intégration du GLB n’est pas revendiquée. Les tests logiciels ne remplacent pas une validation expérimentale H-100.
