# Réunion — translation, forme et résolution, 7 décembre 2026

**Verdict principal : forme résiduelle indéterminée; puissance insuffisante
pour conclure à son absence.** Chronos-T5-mini, q50, b=0, pas1..22 après le
token forcé. P12 : 12 séries/quatre datasets, deux N32/token; R20 : 20 autres
séries, deux N64. Réanalyse rétrospective de 166 400 chemins, **zéro nouvelle
inférence**, aucune écriture Git. [Rapport complet](FPA_TRANSLATION_SHAPE_20261207.md).

**1. Translation — observé, portée limitée.** La RMSE du déplacement moyen,
équilibrée par dataset, est 0,138 IQR sans translation, 0,139 pour l'AR du
contexte et 0,476 pour la famille flexible apprise sur R20 puis évaluée sur
P12. Cette dernière améliore pourtant 7/12 séries et trois datasets en moyenne.
Son échec global vient surtout d'une extrapolation londonienne : un token
de masse 0,018 % prédit jusqu'à 455 IQR. Le modèle figé est conservé sans
retouche posthoc. Échec de ces prescriptions ≠ réfutation des translations
contextuelles possibles, ni preuve d'un mécanisme propre aux TSFM.

**2. Résidu et nature — indéterminé sur P12.** Après centres appris hors
bloc, B/T brut = **1,948 %**, contre des quantiles 97,5 % de **2,173/2,235 %**
sous deux lois résiduelles communes ajustées (399 simulations/fenêtre,
centres réestimés). Aucun des 12 cas ne franchit les deux contrôles; le
retrait de chaque série/dataset, dont Traffic, conserve ce diagnostic.
Après standardisation, 1,668 % reste sous les nuls 1,958/2,182 %. Dispersion
et covariance ne sont pas globalement stables sur P12. London T000624,
IQR 0,04425, est conservée : pour le token 2078 (q=8,15 %), les excursions
au bin supérieur touchent 7/32 puis 1/32 chemins; greedy évolue en sens opposé.
R20 suggère un résidu strict22 sous le seul nul poolé (0,919 % vs 0,827 %;
4/20 séries), sans réplication prospective ni sensibilité gloutonne complète.
Les contrôles connus montrent seulement 0–5 % de puissance sur plusieurs
alternatives de forme à N32 : **non-détection ≠ absence d'effet appréciable**.

**3. Partitions — résolution brute observée, rétention de forme non établie.**
Avec le même estimateur U : B brut/T=2,676 %; K9 retient 21,64 % (top),
86,45 % (quantiles), 94,81 % (DP). Les anciennes références croisées
22,61/87,78/94,23 % sont préservées et reproduites à convention identique.
Les ratios de rétention résiduelle P12 sont suspendus : les groupes
conservent aussi du bruit de centrage. Ni décomposition additive moyenne/forme,
ni gain de temps/précision ou forecasting n'est démontré.

**4. SGA — non mesurable ici.** 974 CSV vérifiés; 326 fenêtres avec SGA,
334 avec MASE, **0/37 fenêtres communes** avec les références P12/R20/C5.
Aucun classement combiné sur des forecasts ou fenêtres différents.

**Une prochaine expérience, non lancée :** 90 min de dimensionnement hors
ligne, zéro Chronos, mêmes alternatives fixées à N32/64/128 et deux
contextes choisis par ordre du manifeste. Falsificateur pour autoriser une
collecte : puissance encore inférieure à 80 % à N128. Une validation
prospective resterait ensuite nécessaire. **Approbation explicite du
chercheur requise; arrêt après cette livraison.**
