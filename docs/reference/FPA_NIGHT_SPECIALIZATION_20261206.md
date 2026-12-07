# Numerical-token specialization: continuation-law resolution and actual cost

Mission lancée le 6 décembre 2026, reprise et assemblage le 7 décembre, 2026-12-07T08:55:44.005300+00:00. **Comparaison prospective de résolution : reproduite dans ce panel.** Le gain de résolution porte sur une petite composante de dispersion sous le modèle, pas sur la précision des prévisions réelles. Rapport complet avec résultats négatifs et limites; [note de réunion en français](FPA_SPECIALIZATION_MEETING_BRIEF_20261206.md).

## Résultats qui changent le cadrage

Sur les12 nouvelles identités, trois par dataset, K9 quantiles retient **87.78 %** de la dépendance énergétique estimée contre **22.61 %** pour top-probabilité. Le gain absolu est **1.726 points de B/T**, intervalle de bootstrap source95% **[0.927 ; 2.663]**; intervalle conditionnel Monte Carlo approximatif **[1.638 ; 1.814]** points. Direction positive sur12/12 sources et4/4 datasets. La rétention est le rapport des moyennes équilibrées de B_groupes/T et B_complet/T; son intervalle source descriptif est[77.84 %;95.26 %]. Ce n'est pas la moyenne des rétentions individuelles.

La dépendance complète vaut seulement **2.65 % de T** en moyenne : conserver87.78 % de cette composante ne signifie pas expliquer autant de variance future. Quantiles conserve2.32 % de T. La coordonnée forcée est exclue de tous ces résultats. L'oracle contigu tenu à part conserve94.33 %; la politique quantile évaluée sur exactement le même U conserve86.41 %. L'oracle est une possibilité dans une classe contiguë, pas une borne globale ni une politique disponible avant continuation.

Le benchmark répond à deux questions séparées. Pour le même B_G quantile, gain RMSE corrigé du forçage de mélange : **-26.80 %, intervalle descriptif conditionnel [-188.47 % ; 53.84 %], fraction bootstrap définie 70.19 %, contre natural_ht_centered**. Face au B_complet commun, l'estimation quantile est un **proxy biaisé** : gain **12.62 %, intervalle descriptif conditionnel [-99.58 % ; 56.98 %], fraction bootstrap définie 79.74 %, contre natural_ht_centered**. Les fractions de bootstrap à MSE définie, les biais, erreurs par référence et coûts ci-dessous empêchent de transformer un rapport instable en victoire. Un résultat négatif sur l'efficacité ne réfute pas le gain de résolution ni tout potentiel de spécialisation.

| Panel / politique K9 | Sources | B complet / T | B groupes / T | Rétention panel | Delta B/T vs top, points |
| --- | --- | --- | --- | --- | --- |
| R exploratoire / top | 20 | 4.25 % | 0.69 % | 16.11 % | 0 |
| R exploratoire / quantiles | 20 | 4.25 % | 3.86 % | 90.82 % | 3.179 |
| P prospectif / top | 12 | 2.65 % | 0.60 % | 22.61 % | 0 |
| P prospectif / quantiles | 12 | 2.65 % | 2.32 % | 87.78 % | 1.726 |
| P secondaire / oracle contigu U | 12 | 2.67 % | 2.52 % | 94.33 % | estimateur U tenu à part |


| Contrôle pratique K9, disponible avant les continuations | R exploratoire rétention | P prospectif rétention | P B_G/T |
| --- | --- | --- | --- |
| DP numérique pondérée | 90.16 % | 94.23 % | 2.50 % |


| Dataset | B complet / T | B quantiles / T | Delta vs top, points |
| --- | --- | --- | --- |
| monash_electricity_hourly | 1.68 % | 1.57 % | 0.795 |
| monash_london_smart_meters | 4.10 % | 3.21 % | 2.356 |
| monash_traffic | 2.91 % | 2.79 % | 2.364 |
| monash_weather | 1.92 % | 1.73 % | 1.389 |


Le contrôle pratique DP numérique conserve 94.23 % sur P, davantage que le candidat quantile préchoisi (87.78 %). Ce renversement du classement R est publié : aucun remplacement de candidat après résultats. Le gain quantiles−top reste positif lorsqu'un dataset entier est retiré, entre 1.513 et 2.036 points. Les cas proches du nul restent inclus; des rétentions individuelles estimées supérieures à100% ou des B_G négatifs sont possibles par bruit Monte Carlo croisé et restent signés, sans contrainte artificielle de monotonie.

## Dessin, arrêt et provenance

Autorisation initiale : pièce jointe,8h murales,18000s modèle,9000s de jobs scientifiques offline/développement/tests,2GiB nouveaux,30min réservées à la clôture. Le registre démarre à 2026-12-06T18:17:06.189853+00:00; échéance initiale 2026-12-07T02:17:06.189853+00:00, inchangée dans les manifestes. Le chercheur a demandé le 6 décembre une pause de l'agent avec maintien du script en cours, puis a explicitement relancé la mission le 7 décembre. La collecte s'est terminée le 6 décembre à 21:20:39 UTC, avant l'échéance initiale. La reprise est bornée à 45 minutes de finalisation sur sorties sauvegardées, zéro nouveau tirage Chronos. **Le temps calendaire dépasse donc huit heures en raison de la pause demandée; il n'est pas présenté comme conforme au plafond mural initial.** Les durées de processus, le développement actif conservativement imputé, la pause et la reprise sont séparés dans les reçus; les plafonds cumulés de calcul sont conservés. Pas de téléchargement, dépendance, entraînement, nouveau checkpoint, cloud, GPU ni écriture Git.

P1 utilise R20 et C5 historiques, toutes réanalyses exploratoires, même avec séparation des blocs. Références brutes vérifiées :128000 chemins R et16000 C. H1 sert seulement à l'inventaire de provenance; ses résidus grossiers ne deviennent jamais des lois token complètes. Le nouveau panel16 éligible a été sélectionné par identité, contexte, calendrier et hash, avec exclusions de tous les anciens catalogues/manifestes et empreintes de contexte; aucun futur observé ne sélectionne une fenêtre. La prévision prudente16 dépassait le solde modèle : **12 ont été figés avant toute nouvelle requête**, pas après résultats. Trois sources/dataset, ordre entrelacé. Capacité sûre de support64, sans tronquer une égalité top-k. Support effectif50 partout dans cette collecte.

Modèle original amazon/chronos-t5-mini, révision bd6a4fde8403b8469acd0abd52852b29dbe61c7b, CPU float32,4 threads,batch32,C512/H32,b0. q50=masque numérique valide,T1,top-k50 incluant les égalités,top-p1. p_sel non tronquée est séparée. Deux blocs indépendants N32 par token, **38400 chemins de référence**,12 sources seulement; les mêmes12 sont utilisées pour le benchmark, pas12 sources supplémentaires. Huit répétitions, cinq plans de tirage; les trois estimateurs naturels partagent leurs chemins. Les objets/pilotes/graines/coûts restent identifiables, y compris les échecs techniques.

Les mêmes fenêtres/calendriers/senseurs peuvent être corrélés; source originale ne signifie pas indépendance de population ni absence du préentraînement. Les intervalles source resamplent les IDs à l'intérieur des quatre datasets fixes; ils ne démontrent ni prévalence générale ni transfert à d'autres modèles. Aucun bootstrap ne traite les tokens, branches ou coordonnées temporelles comme des sources indépendantes.

## Estimateurs et comparaison des partitions

Avec rho(x,y)=||x−y||/sqrt(L)/IQR_contexte, M_ij=E rho(Y_i,Y'_j), T=q'Mq et B=q'Mq−sum_i q_i M_ii. ED_ij=2M_ij−M_ii−M_jj après symétrisation cohérente du bloc croisé. Pour les masses q_g et mélanges exacts P_g, B_G=T−sum_g q_g E rho(P_g,P'_g); la perte vaut sum_g(1/q_g)sum_i<j dans g q_i q_j ED_ij. Tests par énumération vérifient les facteurs, l'extraction d'un singleton, K1=0 et K_complet=B. Les estimations signées restent signées. Les mélanges exacts conservent la loi marginale et T; la perte concerne la résolution des labels.

Primaire strict22=1..22; secondaire full31=1..31; early8=1..8 et late8=15..22. Le token forcé0 est exclu. J signé est exporté séparément, en unités originales et IQR. Une seule normalisation par l'IQR historique, aucune échelle issue des futurs. Les moyennes sur ces supports différents ne sont pas un estimand interchangeable.

Budgets K3/5/9/17 **groupes**, ancrages1/complet : top(K−1 singletons incluant greedy+résidu), singletons aléatoires+résidu, groupes aléatoires de tailles équilibrées(16 graines toutes conservées), équilibrage de masses sans ordre numérique, intervalles de largeur approximative, quantiles pondérés et DP numérique exacte. Les égalités/atomes lourds/valeurs décodées dupliquées ont des règles déterministes non vides; K sature au support, masses/labels sont exportés. Les groupes numériques suivent les valeurs décodées, pas le rang de probabilité ni un ID supposé ordinal.

L'oracle contigu optimise la perte énergétique du bloc d'apprentissage; l'oracle singletons extrait gloutonnement du résidu. Apprentissage sur U0, évaluation sur U1, puis inversion; directions moyennées dans la source, jamais comptées comme deux sources. Les politiques pratiques sont réévaluées sur le **même U** pour mesurer leur écart à l'oracle. U retire les paires d'un chemin avec lui-même, n(n−1), et exige les effectifs requis. L'optimum contigu et l'extraction gloutonne ne sont pas un optimum de toutes les partitions. Aucun oracle n'accède aux références pour choisir les tirages de production.

Sur R exploratoire, les quantiles retiennent90.82 % contre top16.11 %, équilibrage de masses19,42% et groupes aléatoires15,38% : l'ordre numérique apporte davantage qu'un simple changement de famille ou de masse résiduelle. Le proxy de variance du **point forcé**, distinct des continuations, donne top15,40%,quantiles90,09%,DP98,04%. La variante quantile diffère légèrement du proxy historique89,7% à cause de sa règle de frontière/non-vacuité; ce proxy n'est jamais présenté comme preuve de dépendance post-fork.

![Qualité exploratoire avec estimateur tenu à part commun](../../result/specialization_night_20261206T181706Z/review_assets/development_quality_vs_K.png)

![Qualité sur les nouvelles sources;oracles secondaires](../../result/specialization_night_20261206T181706Z/review_assets/prospective_quality_vs_K.png)

## Coût et erreur : mêmes cibles, puis proxy commun

Un groupe tire un vrai token selon q_i/q_g avant la continuation conditionnée sur tout son propre préfixe. Aucun centroïde ni token représentatif ne remplace un mélange exact. Traces tiny-T5 de tous les logits utilisés, cas partiels/mélangés, tests de loi marginale et replay local vérifient le collecteur. Calibrage historique2 sources x2 répétitions x5 méthodes :307,450s de processus, coûts11,544..18,369s;9 536 chemins. Diagnostic marginal historique max|z|2,083, descriptif, plus identité algébrique.

Chaque méthode/répétition paie requête q/encodeur,groupement,32 chemins pilotes indépendants,allocation/arrondi,choix des tokens, génération,déquantisation,validation,publication atomique et estimation. Les effectifs finaux sont figés depuis le pilote avant leurs tirages;minimum2/groupe/bloc, correction explicite de lot partiel,cap512/bloc, cible16s, bande[0,8;1,25]. Ordre des méthodes tournant, aucun arrêt sur estimation ou retrait d'une répétition lente. Démarrage commun mesuré et amorti. Les références ne sont pas une dépense de déploiement mais leur coût de recherche est compté.

Amendement technique **avant tout tirage benchmark**, sans ouverture des statistiques prospectives : les mêmes chemins naturels alimentent quatre cibles; leur coût de déploiement inclut uniquement le groupement et l'estimation de la cible déployée, plus tous les coûts communs. Chaque temps retiré est mesuré comme calcul d'une autre cible; `research_total_seconds` et le budget processus conservent tout. Ni panel, estimand, politique, graines, répétitions ni bande de coût ne changent. La collecte de référence et son gel initial restent intacts.

MSE corrigée signée=(estimation−R0)(estimation−R1), avec R0/R1 U indépendants et indépendants du benchmark. Les références de groupe conservent les **strates token d'origine** et leurs q; les concaténer naïvement comme iid mélange donnerait des poids incorrects. Jackknife exact delete-one sur chaque strate, covariance jointe des partitions; tests contre recalcul littéral. Les perturbations de référence sont communes aux comparateurs; les estimateurs naturels partagent aussi leurs indices de répétition. Intervalles source,seules répétitions et seule référence sont exportés séparément. Approximation normale/jackknife au bord : pas de garantie de couverture exacte.

Une MSE corrigée négative rend la RMSE non définie; elle n'est jamais mise à zéro. Les intervalles RMSE et gain du lecteur gelé sont calculés **uniquement parmi les réplications bootstrap où les MSE nécessaires sont positives** : ce sont des intervalles descriptifs conditionnels, pas des intervalles à couverture95% inconditionnelle. Leurs fractions définies sont toujours données; les quantiles de MSE signée, incluant les négatifs, sont exportés séparément dans `signed_MSE_intervals.csv`. Si la référence laisse fréquemment la MSE au bord ou négative, aucune victoire statistique de précision n'est déclarée. Biais carré corrigé et variance inter-répétition sont séparés. Une faible erreur d'un autre B_G ne vaut pas meilleure estimation de B_complet. Les proxies K9 ont un biais structurel : le tableau commun B_complet l'inclut. Les comparateurs forts sont MC IPW,HT centré,poststratification corrigée d'inclusion des strates absentes,et forçage uniforme complet. Tous les coûts,cas défavorables et erreurs sur chacune des références sont visibles.

| Cible | Méthode | RMSE corrigée | RMSE naïve | Biais | Secondes | Fraction bootstrap MSE>0 |
| --- | --- | --- | --- | --- | --- | --- |
| full | natural_ipw_distance | 0.020813 | 0.021050 | -0.001698 | 15.214 | 98.90 % |
| full | natural_ht_centered | 0.005258 | 0.006128 | -0.001462 | 15.214 | 85.44 % |
| full | natural_poststratified | 0.006878 | 0.007564 | -0.001308 | 15.214 | 91.35 % |
| full | uniform_full | 0.012419 | 0.012812 | -0.000949 | 14.847 | 96.90 % |
| full | proxy_numeric_quantile | 0.004595 | 0.005570 | -0.002266 | 15.015 | 82.79 % |
| full | proxy_prob_top | 0.008588 | 0.009147 | -0.006009 | 15.188 | 91.90 % |
| full | proxy_numeric_dp | 0.003515 | 0.004719 | -0.001530 | 15.087 | 72.64 % |
| numeric_quantile | natural_ipw_distance | 0.004390 | 0.005412 | -0.000705 | 15.214 | 82.64 % |
| numeric_quantile | natural_ht_centered | 0.003260 | 0.004544 | -0.001080 | 15.214 | 77.04 % |
| numeric_quantile | natural_poststratified | 0.003426 | 0.004664 | -0.001013 | 15.214 | 77.34 % |
| numeric_quantile | numeric_quantile | 0.004134 | 0.005206 | -0.001322 | 15.015 | 79.49 % |
| prob_top | natural_ipw_distance | 0.008515 | 0.009078 | 0.000037 | 15.214 | 92.05 % |
| prob_top | natural_ht_centered | 0.003927 | 0.005031 | -0.001347 | 15.214 | 77.04 % |
| prob_top | natural_poststratified | 0.004220 | 0.005263 | -0.001396 | 15.214 | 77.74 % |
| prob_top | prob_top | 0.002162 | 0.003817 | -0.001052 | 15.188 | 69.78 % |
| numeric_dp | natural_ipw_distance | 0.003832 | 0.005251 | -0.000561 | 15.219 | 77.49 % |
| numeric_dp | natural_ht_centered | 0.002448 | 0.004345 | -0.001274 | 15.219 | 74.14 % |
| numeric_dp | natural_poststratified | 0.001959 | 0.004090 | -0.001246 | 15.219 | 72.19 % |
| numeric_dp | numeric_dp | 0.002085 | 0.004152 | -0.001099 | 15.087 | 70.34 % |


| Cible | Ratio coût candidat/comparateur | Sources dans bande | Gate de coût |
| --- | --- | --- | --- |
| full | 0.9875 | 100.00 % | True |
| numeric_quantile | 0.9875 | 100.00 % | True |
| prob_top | 0.9991 | 100.00 % | True |
| numeric_dp | 0.9923 | 100.00 % | True |


Conclusion de coût/précision : les coûts sont correctement appariés, mais **l'avantage d'estimation reste indéterminé**. Sur le même B_G quantile, l'estimation ponctuelle est26,8% moins précise en RMSE que HT naturel centré; le proxy quantile du B complet est12,6% meilleur en point, avec biais structurel et une incertitude trop large pour conclure. Le contrôle DP a aussi une erreur ponctuelle de proxy plus faible; il reste secondaire et ne remplace pas le candidat après résultats. Ces observations ne réfutent ni le gain de résolution ni tout régime futur utile.

![Erreur et coût réellement mesurés](../../result/specialization_night_20261206T181706Z/review_assets/actual_error_vs_cost.png)

## Issues temporelles et régimes de sensibilité

Famille figée18 : moyennes early/late/strict/full,changement,pente,cumul,amplitudes q90/q10,durées au-dessus/en-dessous,événements de franchissement,inversion avec deadband,timing argmax/argmin et premier franchissement avec no-cross explicite. Seuils contexte-last±0,5IQR,deadband0,1IQR. Corrections entre/total par produits de moyennes de blocs indépendants; événements Var_q(P(E|token))/(p(1−p)); catégories par trace de variance one-hot. Une issue constante est **indéfinie**, pas zéro information; les effectifs définis sont exportés. Les fonctionnelles ne sont pas directement classées comme une seule notion d'utilité.

Les contrôles persistent J,AR1 et AR(p) sont ajustés sur l'historique seulement. Ils définissent des issues transformées différentes; leur rejet ou leur reste de signal ne prouve pas une information au-delà du J exact, lequel identifie presque le token, ni une non-linéarité intrinsèque. Les diagnostics de plateaux/near-ties sont pondérés par q. Les premiers diagnostics génériques à effectifs forcés égaux sont étiquetés comme tels, sans prétention naturelle. Aucune supériorité du timing ne découle d'un argmax instable.

| Issue prospective secondaire | Fonctionnelle | Sensibilité complète | Sensibilité K9 | Sources définies /12 |
| --- | --- | --- | --- | --- |
| argmax22 | categorical_trace | 3.48 % | 3.38 % | 12/12 |
| argmin22 | categorical_trace | 0.45 % | 0.39 % | 12/12 |
| cross_above | event | 2.40 % | 1.96 % | 10/12 |
| cross_below | event | 0.55 % | 0.52 % | 5/12 |
| cumulative_deviation | scalar | 7.16 % | 6.11 % | 12/12 |
| directional_reversal | event | 0.23 % | 0.21 % | 7/12 |
| duration_above | scalar | 2.10 % | 1.17 % | 10/12 |
| duration_below | scalar | 1.45 % | 1.22 % | 10/12 |
| early_mean | scalar | 14.49 % | 11.22 % | 12/12 |
| first_cross_above | categorical_trace | 2.55 % | 2.06 % | 10/12 |
| first_cross_below | categorical_trace | 0.80 % | 0.74 % | 10/12 |
| full31_mean | scalar | 5.81 % | 4.95 % | 12/12 |
| late_mean | scalar | 3.08 % | 2.54 % | 12/12 |
| q10_amplitude | scalar | 4.69 % | 3.23 % | 12/12 |
| q90_amplitude | scalar | 8.51 % | 7.58 % | 12/12 |
| signed_change | scalar | 11.35 % | 10.78 % | 12/12 |
| slope | scalar | 3.58 % | 3.23 % | 12/12 |
| strict22_mean | scalar | 7.16 % | 6.11 % | 12/12 |


Pour une moyenne/probabilité E[Z], sqrt(1−S_i) est une limite idéale de RMSE par source à coût unitaire et allocation proportionnelle; **ce n'est pas** une promesse pour B, les prévisions réelles ou le coût mesuré. Appliquer cette formule à la moyenne des S_i ne définit pas un gain RMSE global sur des sources hétérogènes. R favorise early-mean(S moyen15,37%) plutôt que late-mean(1,40%);P donne respectivement14,49% et3,08%,ce qui suggère un potentiel ciblé sur les premières coordonnées. Les contrôles et les18 issues sont tous exportés. Les champs d'effectif attendu d'événement emploient un nombre de chemins naturels égal à la référence exhaustive, pas le budget mural du benchmark. Les résumés à variance définie ont leurs dénominateurs explicites; une issue constante n'est pas assimilée à une dépendance nulle.

Traffic T000758/T000561 sont des cas historiquement post-sélectionnés, pas une preuve prospective de régime. Les20 R et contre-exemples restent inclus. Les contrôles Traffic sont appariés par caractéristiques contexte/q avant révélation de leur B, sans recherche d'un minimum de B. Entropie q,étendue numérique,IQR,autocorrélation,tendance,intermittence et suppression d'un dataset sont exploratoires;aucun classifieur de régime n'est entraîné. Les tableaux et profils incluent la sensibilité à ces deux sources. Les résolutions physiques diffèrent : London30min,Electricity/Traffic1h,Weather1jour.

![Fonctionnelles d'issues;estimations signées](../../result/specialization_night_20261206T181706Z/review_assets/prospective_outcome_heatmap.png)

![Toutes les20 sources R,coordonnée forcée exclue](../../result/specialization_night_20261206T181706Z/review_assets/all_development_conditional_profiles.png)

## Allocation complète : possibilité, pas campagne supplémentaire

Pour le noyau induit par la distance, A=diag(q)−qq',Bhat=2sum A_ij<m_i0,m_j1>. La variance/4 est sum_i s_i²(1/n_i0+1/n_i1)+sum_ij A_ij² tr(C_i C_j)/(n_i0 n_j1),avec v_i=sum_j A_ij mu_j et s_i²=<v_i,C_i v_i>. L'énumération exacte et la simulation valident le facteur4 et le terme quadratique,qui persiste quand le premier ordre est nul. Ce n'est pas un théorème nouveau.

Huit R choisis par ordre équilibré,16 chemins sauvegardés/token/bloc : moments bloc0 pour allocation,bloc1 pour diagnostic fini;256 rééchantillonnages indépendants **du pool fini**,pas256 nouveaux tirages modèle. Gain RMSE moyen par source face à uniforme : influence historique-3.81 %,oracle régularisé11.55 %,q-proportionnel11.85 %. L'oracle empirique régularisé entier/glouton n'est pas global et ne bat pas clairement la règle q simple tenue à part. Son accès gratuit aux moments n'est pas implémentable;lots,pilote et coût réel restent séparés. Le pilote historique2/token avec auto-distances est bruyant;ses tirages finaux indépendants conservent l'absence de biais de B. Aucun bug mathématique de cet estimateur final n'a été démontré,et l'ancien benchmark négatif reste inchangé. Pas de nouvelle campagne d'allocation seule.

## Audit développeur, reproduction et limites

Défaut hérité confirmé : conversion silencieuse des labels fractionnaires avant validation. Reproducteur pré-fix3 échecs,correction exigeant des entiers/matrices finies,régressions. Les labels historiques sont entiers;R20 etC5 reproduisent les métriques canoniques à l'arrondi CSV près,aucun changement de conclusion historique. Erreurs de développement conservées : console cp1252,psutil absent(remplacé par API Windows),publication inter-parents refusée par le garde existant,champ rng textuel,réservation RNG trop large avec collision sur combinaison jamais utilisée,intervalle C à une source/dataset corrigé dans v2,scan H1 profond arrêté au plafond. Aucun échec n'est effacé;voir `development_defect_audit.md` et `failure_journal.jsonl`.

Tests réellement exécutés : dernière suite complète **503 passes en201.34s**,commande `.venv/Scripts/python.exe -m pytest -q`;puis **1 nouveau test ciblé** de l'export de frontière,avec conservation des MSE négatives et des entrées scellées. Aucun total504 n'est présenté comme suite complète exécutée.434 était la suite initiale,493 une suite intermédiaire. Les plafonds atteints par les premières tentatives de tests,oracles et index brut sont conservés et imputés;aucune répétition scientifique lente n'est supprimée. L'index a été accéléré après mesure en calculant le hash du marqueur une seule fois par fenêtre plutôt qu'une fois par objet;le second audit complet réussit en14,331s,contre une première tentative interrompue à238,076s,avec les mêmes vérifications brutes. Budget à clôture scientifique : modèle **8841.112s**,jobs offline **2551.859s**,développement interactif conservativement compté séparément;pic arbre modèle **1.642GiB**. Temps calendaire à assemblage14.644h,pause explicitement comprise. Coûts d'export/préservation et UTC final dans `complete.json`,sans prétendre qu'un checkpoint atomique est un commit Git.

Niveaux : **observé**=valeurs de ce panel et coûts/résolution mesurés; **suggéré**=l'ordre numérique donne une meilleure exploration à résolution réduite; **hypothèse**=transfert à d'autres positions/checkpoints/régimes; **réfuté**=un mélange résiduel exact perdrait la loi marginale ou T; **non établi**=gain de forecasting/calibration,causalité neuronale,nouveauté générale ou efficacité universelle. Une faible dépendance absolue,le bruit des références N32,les sources Traffic influentes,la corrélation des capteurs et la spécificité q50 limitent la portée.

## Antériorité et contribution possible

[Bigelow et al.](https://arxiv.org/abs/2412.07961) établissent déjà le forking de tokens générés et l'analyse d'issues. [Forking Fast](https://arxiv.org/html/2608.19611v1) lisse des distributions catégorielles à travers des positions;sa cible diffère de la résolution numérique d'un seul préfixe. [Chronos](https://arxiv.org/abs/2403.07815) fournit l'échelle/quantification autoregressive. L'apport envisagé est empirique : structure ordonnée des tokens et frontières résolution/précision/coût, pas un nouveau mécanisme de forking.

[Da Veiga](https://arxiv.org/html/2101.05487v1) fournit la sensibilité de distributions par noyaux et la variance totale généralisée :B/2 est une variance de moyennes en RKHS,B/T une sensibilité normalisée. Aucune ANOVA d'entrées indépendantes n'est transférée aux tokens autorégressifs. [Etore–Jourdain](https://arxiv.org/abs/0711.4514) et [Owen](https://artowen.su.domains/mc/Ch-var-is.pdf) sont des antériorités d'allocation/pondération classiques;leurs garanties ne deviennent pas un optimum de notre statistique quadratique. [Song–Wang](https://journal.r-project.org/articles/RJ-2011-015/) précède la DP unidimensionnelle. L'identité de coarsening et la DP pondérée ne sont pas la nouveauté. La soumission OpenReview potentiellement proche reste bloquée forum/PDF/API;**nouveauté non établie**,aucune revendication de première interprétabilité TSFM.

## Artefacts et commande de reproduction

RUN=`result/specialization_night_20261206T181706Z`. Plans,gel initial et amendement benchmark,graines,manifeste brut,matrices token×token,assignations cross-fit,CSV par source/K/support/politique/issue/répétition,coûts,échecs et copies de code y restent. Les sorties historiques ne sont jamais réécrites. [Matrices compactes](../../result/specialization_night_20261206T181706Z/compact_token_matrices.zip),[manifest compact](../../result/specialization_night_20261206T181706Z/compact_matrix_manifest.json),[résumé machine](../../result/specialization_night_20261206T181706Z/specialization_result_summary.json),[revue Git](../../result/specialization_night_20261206T181706Z/GIT_HANDOFF.md). Le handout est `docs/chatgpt-handout.zip`;chemin/taille/SHA256 exacts et vérification de contenu final sont dans `delivery_verification.json` et la réponse de clôture.

Une commande,aucune inférence,sortie NEUVE :

```powershell
.\.venv\Scripts\python.exe scripts/viz/reproduce_chronos_specialization.py --root result/specialization_night_20261206T181706Z --output result/specialization_night_20261206T181706Z/NEW_REPRODUCTION
```

La reproduction effectivement exécutée est `reproduction_final/`, avec le même appel plus **`--scope primary`** : toutes les12 sources P, tous les supports/K, les oracles sur U tenu à part, l'allocation finie et les contrôles de frontière. C'est un sous-ensemble prospectif complet déclaré pour respecter le temps de clôture, sans sélection de cas favorables. Les CSV et leur couverture sont vérifiés octet par octet. La réexécution intégrale des huit pipelines, notamment coût et issues temporelles, n'a pas été tentée dans la reprise; les sorties correspondantes ont été auditées mais ne sont pas présentées comme entièrement reproduites. La réanalyse historique25 contextes avait déjà été vérifiée avant la pause. Les matrices contiennent q,valeurs décodées,IQR,coordonnées,blocs,U/croisé,N et hashes;aucun contexte brut,trajectoire brute ni poids modèle n'entre dans le ZIP compact. Les sources Git ne sont pas une sauvegarde des données. Branchemain,HEAD pré-commit chercheurdc00da3120d2193d11cd7acbdb8e6063405ec151;aucune écriture Git,Codex ne connaît pas de nouveau SHA avant commit du chercheur. Statut exact,chemins/motifs,commandes de staging sélectives proposées et message de commit : GIT_HANDOFF.md. Résultats,datasets,checkpoints,caches etZIP restent ignorés.

## Une seule prochaine recommandation bornée — non exécutée

Une revue de cadrage scientifique de 45 minutes, zéro nouveau tirage modèle et zéro nouvelle expérience : construire un argument de papier centré sur la résolution numérique des lois conditionnelles, avec la frontière coût/précision et les contre-exemples au premier plan. Falsificateur : si le gain de résolution n'est pas robuste aux sources influentes ou recouvre entièrement une antériorité proche, ne pas promouvoir cette contribution. Le chercheur examine ce rapport et approuve explicitement toute prochaine expérience.


Final integrity scope: Final whole-run byte rehash exceeded its120s ceiling and is not claimed complete. All1524raw objects/arrays were independently checksum-audited;all444compact matrices and final handout hashes/CRC/links were verified. Exit inventory records file stats and references those validated manifests instead of rehashing every payload again.
