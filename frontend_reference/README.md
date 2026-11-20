# Interface 3D de référence — H-100 REV6

`gas_turbine_3d_reference.html` est l'interface WebGL du projet H-100. Le body principal est chargé depuis `assets/h100_rev6_body.glb`, une tessellation d'affichage des 135 composants STEP REV6. Le GLB est organisé en groupes HP/LP, stator, carter, combusteur, compresseur, turbine et skid.

Les rotors HP et LP sont animés séparément à partir des valeurs `state.hp_rpm` et `state.rpm`. Les états proviennent soit du mode démo local explicitement indiqué, soit de l'instantané JSON H-100 reçu en lecture seule par `/api/h100/state`. Le pont HTTP ne commande aucune machine.

Le solveur physique Python, le contrat SCADA et la logique d'acquisition ne sont pas modifiés par l'intégration graphique. Les indicateurs qui ne sont pas présents dans le contrat de télémétrie restent indisponibles (`n.d.`).

Les géométries internes REV6 sont des estimations de reconstruction, pas des dimensions OEM certifiées. Le GLB ne remplace pas les fichiers STEP B-rep pour les opérations CAO. Les animations de flux et couleurs thermiques sont des aides visuelles, pas une CFD ou une mesure de température de métal.
