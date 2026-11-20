# V70.3 — matching couplé et calibration

## 1. Matching multiphysique disponible

Le solveur ajuste deux inconnues :

\[
\mathbf{x}=\begin{bmatrix}\dot m_a & N\end{bmatrix}^T
\]

Le rapport combustible/air est conservé et la charge électrique est imposée. À chaque itération, les modèles compresseur, combustion, refroidissement, turbine et arbre sont recalculés. La pression de refoulement compresseur et la pression d'expansion sont donc réévaluées par le modèle de composants, et les rendements viennent des cartes CSV lorsqu'elles sont chargées, sinon des valeurs illustratives.

Les résidus résolus sont :

\[
R_m=\dot m_g-\dot m_{\mathrm{cap,turb}}=0
\]

\[
R_P=\eta_m P_t-P_c-P_{\mathrm{accessoires}}-\frac{P_{\mathrm{charge}}}{\eta_g}=0
\]

Le solveur ne déclare la convergence que si les deux résidus relatifs sont inférieurs aux seuils configurés (0,5 % débit et 1 % puissance) et si l'optimiseur a convergé. Les limites d'air sont 50–150 % du débit initial et les limites de vitesse 70–120 % de la vitesse nominale. Ce sont des bornes numériques de recherche, pas des limites constructeur.

La pression est recalculée par les modèles/carte compresseur et les pertes déclarées ; elle n'est pas un troisième degré de liberté indépendant. Pour identifier la relation réelle pression-débit-vitesse, il faut les cartes OEM et les données de perte de charge.

## 2. Cartes

- Compresseur : CSV 2D (vitesse corrigée, débit corrigé) vers rapport de pression et rendement.
- Turbine : CSV 3D (vitesse corrigée, rapport d'expansion, débit corrigé) vers rendement.
- Capacité de passage turbine : fit Stodola distinct sur plusieurs mesures indépendantes.

Les interpolateurs refusent les points hors de l'enveloppe de mesure. Aucun point OEM n'est livré dans le dépôt.

## 3. Calibrations matériaux

`calibration/material_calibration.py` ajuste les coefficients Larson-Miller, Manson-Coffin et Paris à partir de données d'essais. Les fonctions retournent les coefficients, le nombre de points et une erreur d'ajustement. Les paramètres ajustés doivent ensuite être évalués sur un jeu de validation indépendant et comparés aux tolérances matériau applicables.

## 4. Combustion

Le calcul Cantera expose les erreurs relatives des bilans élémentaires C/H/O/N. `scripts_cantera_convergence.py` compare les sorties pour plusieurs nombres de cellules PFR. La stabilité numérique ne remplace pas une validation expérimentale du brûleur.

## 5. Commandes

```bash
pytest -q
python -m compileall -q .
python main.py --combustion-mode reduced --solve-matching
python main.py --combustion-mode cantera
python scripts_validate_cantera.py
python scripts_cantera_convergence.py
```

Pour utiliser des données réelles :

```bash
python main.py --combustion-mode reduced --solve-matching \
  --compressor-map calibration/compressor_oem.csv \
  --turbine-map calibration/turbine_efficiency_oem.csv \
  --stodola-calibration-csv calibration/turbine_flow_test.csv
```

Le mode réduit est réservé à la régression logicielle ; la calibration finale et la validation de combustion doivent être conduites avec le modèle Cantera et des mesures qualifiées.
