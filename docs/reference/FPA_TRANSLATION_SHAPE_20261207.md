# Translation et forme des lois conditionnelles de Chronos — sprint du7 décembre2026

**Résidu de forme sur P12 : indéterminé, avec faible puissance documentée.**
Le score recentré est positif (1,948 % de la dispersion brute), mais ne dépasse
pas les deux nuls empiriques complets (quantiles97,5 % :2,173 % et2,235 %).
Aucune des12 séries ne franchit ce double contrôle. Ce résultat ne démontre
ni translation pure ni absence de structure. La résolution numérique des
lois **brutes** reste observée; sa préservation d'un résidu de forme ne l'est pas.
[Note de réunion d'une page](FPA_TRANSLATION_SHAPE_BRIEF_20261207.md).

Mission hors ligne bornée à cinq heures, départ10:23:37UTC; échéance initiale
15:23:37UTC. Le chercheur exclut ensuite les interruptions dues aux limites
d'usage Codex. L'intervalle sans calcul11:57:37,260118–13:24:08UTC,86,512 minutes,
est exclu conservativement; **les calculs de fond restent comptés**. Échéance
après cette première pause : 16:50:07,739882 UTC. La seconde exclusion est
13:43:51,702506–14:40:12 UTC, soit 3380,297494 secondes; son début inclut
une marge conservatrice de 120 secondes après la dernière écriture pour
compter les inspections finales. Exclusion cumulée : 8571,037376 secondes;
échéance ajustée **17:46:28,037376 UTC**, réserve finale 30 min. Plans et
deux reçus de pause conservés. Aucun élargissement de grille ou budget
modèle n'en résulte. Le plafond de cinq heures de temps comptabilisé reste fixe.
Racine : `result/translation_shape_20261207T102337Z/`.

## Question et périmètre figés

Une intervention sur le premier token **généré** modifie-t-elle la loi des
continuations numériques autrement que par une translation vectorielle ?
L'expérience concerne Chronos-T5-mini, révision
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, contexte512, horizon32, b=0,
politique effective **q50** : masque numérique valide, température1, top-k50
incluant les égalités, top-p1. La softmax valide non tronquée `p_sel` reste
distincte. Le préfixe avant b=0 est vide; le token de référence est glouton,
les suffixes sont des tirages stochastiques conditionnés sur leur préfixe complet.
Ni perturbation de l'entrée historique ni causalité sur le système réel.

P12 est le panel principal :12 séries originales, trois dans chacun des quatre
datasets London/Electricity/Weather/Traffic, support positif effectivement50,
deux blocs N32/token,38400 trajectoires sauvegardées. R20 apporte20 autres
séries, cinq/dataset, deux N64/token,128000 trajectoires. Aucun identifiant de
série ni contexte n'est commun aux panels. P12 était prospectif pour la
résolution originale; **tous les tests de forme de ce sprint sont rétrospectifs**.
Les mêmes fenêtres et chemins évaluent chaque explication. Une série est une
unité; tokens, horizons et sens du partage ne sont pas des réplications de séries.

Coordonnées principales1..22, secondaires15..22, toutes strictement après la
coordonnée forcée0. Une même IQR du contexte normalise toutes les branches
d'une fenêtre. L'IQR, les chemins/tokens, les matrices historiques et les
manifestes sont vérifiés; aucun futur observé ne sert à ajuster une translation.
Inventaire, règles et splits : `inventory/`, `analysis_protocol.json`,
`exact_block_draw_identity_manifest.csv`, `q50_token_partitions.csv` sous la racine.

## Estimateurs et explications comparées

Pour un support de d coordonnées, rho(x,y)=||x−y||₂/sqrt(d), après division
par l'IQR du contexte. Dans le bloc d'évaluation, M_ij est la moyenne des
n² distances si i≠j; M_ii utilise seulement les n(n−1) paires de chemins
distincts. Les comparaisons entre tokens portent donc sur des tirages
indépendants, sans auto-paire. Avec les poids q exacts :

```
T = q' M q
B = T − sum_i q_i M_ii
ED_ig = 2 M_ig − M_ii − M_gg
B_G = T − sum_g q_g E[rho(Y_G,Y'_G)]
```

B est une dépendance énergétique, T une dispersion énergétique; leur rapport
n'est pas une fraction de variance au sens quadratique. L'estimation finie
de B et des contrastes reste signée. K1 donne0; K=support restitue B. Chaque
loi de groupe est le mélange exact pondéré par q_i/q_g. Les labels K9
`prob_top`, `numeric_quantile`, `numeric_dp` dépendent exclusivement des q et
valeurs décodées d'origine, avant toute transformation. Le recentrage se fait
**par token avant mélange**. Une partition exacte conserve la loi marginale.

Quatre explications utilisent les mêmes sorties d'évaluation : aucune
translation; AR(p) ridge déjà spécifié dans le dépôt et ajusté sur le contexte;
translation flexible hors série; centres conditionnels estimés sur l'autre
bloc. L'AR translate la loi gloutonne par J signé × réponse impulsionnelle,
J étant le saut de la coordonnée forcée, conservée séparément de la réponse
future. Un échec de cet AR est une limite de cette prescription, pas une
identification de mécanisme neuronal.

La famille flexible est figée avant les nouveaux effets : six colonnes
J, J×lag1, J×corrélation saisonnière du contexte,
J×log(1+écart-type des différences/IQR), J×tendance/IQR, J×|J|;
ridge multi-sortie λ=0,01, sans intercept, échelle RMS des colonnes apprise
uniquement sur les séries d'entraînement. Toutes les colonnes sont nulles
quand J=0. R20 entraîne le modèle évalué sur P12; R20 est ensuite évalué
en laissant chaque série hors entraînement. Les poids équilibrent datasets,
séries puis branches q50. Aucune interpolation au sein d'une série connue
n'est présentée comme une validation hors série. Les intervalles source du
modèle R→P conditionnent sur cet entraînement; ils n'en intègrent pas l'incertitude.

Le déplacement conditionnel appris sur A est utilisé sur B, puis inversement.
Les deux sens sont moyennés dans la série. L'erreur quadratique observée des
moyennes inclut le bruit fini. Pour les prescriptions fixées indépendamment
de la série évaluée, le produit des erreurs de déplacement des deux blocs
est aussi exporté comme estimation signée de MSE; **pas pour les centres
mutuellement appris**, dont les erreurs ne sont pas indépendantes.

## Bruit de centrage, hypothèses nulles et contrôles

Les centres A ne sont pas les moyennes populationnelles. Conditionnellement
aux centres estimés, la mesure porte sur des lois décalées par ces centres.
Même sous Y_i=m_i+epsilon, avec une même loi vectorielle pour tous les
tokens, le pipeline peut créer un B recentré positif. Le produit croisé de
deux blocs recentrés l'un par l'autre n'est **pas** un estimateur à blocs
indépendants. Les calculs bruts sont refaits avec la même convention U et les
mêmes effectifs; la convention croisée historique est vérifiée séparément.

Un microbenchmark synthétique précède les nouveaux effets réels. Le contrôle
principal reproduit, par fenêtre, support complet, q exacts, N, deux blocs,
deux sens, supports et partitions. Chaque réplication tire des **vecteurs
temporels complets indépendants**, puis réestime les centres. Les coordonnées
ne sont jamais rééchantillonnées indépendamment. Trois lois communes :
Gaussian AR1 rho0,7 à profil marginal fixé; pool empirique des résidus
intra-token/bloc, équipondéré entre tokens; résidus des seuls chemins gloutons.
La correction sqrt(n/(n−1)) compense la variance perdue en centrant chaque
bloc empirique. Les lois empiriques sont des **hypothèses nulles ajustées**,
pas des tests exacts; le pool glouton est petit et peut manquer des queues.
Aucun troisième bloc de nuisance indépendant n'est disponible.

Les quantiles du nul sont rapportés sur le **même T brut observé et fixé**
que B recentré, avec précision Monte Carlo des rangs/valeurs. La synthèse
équilibre les datasets. Le bootstrap de séries dans les datasets fixes est
séparé du bruit conditionnel simulé; aucun rééchantillonnage ne devient de
nouveaux tirages Chronos. Une soustraction de moyenne nulle est seulement
un diagnostic, sans absence de biais démontrée.

Le contrôle même-token réserve des moitiés disjointes aux deux centres et
aux deux lois d'évaluation, N/2; les vrais contrastes sont recalculés à N/2.
Ce contrôle est **par paire** et ne remplace pas le nul de B sur tout q50.
Les alternatives connues préfixées modifient graduellement l'échelle, la
covariance temporelle à variances marginales égales ou la forme t5 à mêmes
deux premiers moments. TypeI et puissance ne valent que pour ces scénarios.

Diagnostics secondaires : écarts-types par horizon, produits entre blocs
indépendants des différences de variances/covariances à la loi gloutonne,
norme de Frobenius et lags1/4/8. Les produits signés évitent de compter le
carré du bruit d'estimation comme signal. Leur normalisation par une
dispersion estimée reste descriptive. Les covariances22D/N32 sont bruitées.
Le centrage et la standardisation utilisent exclusivement le bloc appris,
plancher d'écart-type0,01IQR; sensibilités0,005/0,02. Un nul supplémentaire
de forme commune permet les échelles token/horizon ajustées et réestime les
écarts-types à chaque simulation, y compris les effets du plancher. Son
résidu peut refléter forme marginale **ou** dépendance temporelle, sans
attribution automatique à une copule. Ces diagnostics ne décomposent pas ED.

Le gate descriptif préfixé demande que B dépasse le quantile97,5% des deux
nuls empiriques poolé et glouton. Sinon : **indéterminé**, pas absence de
structure. Aucun seuil d'importance pratique n'est inventé. Les ratios de
rétention résiduelle sont suspendus si le dénominateur est indiscernable;
les pertes absolues/T restent visibles et les groupes ont leur propre nul.

## Résultats, audit londonien et portée

### Translation : échec global de ces prescriptions, hétérogénéité conservée

| P12, strict1..22 | RMSE observée des moyennes, IQR | MSE moyenne corrigée par produit entre blocs | ED q-pondérée à greedy / T brut | B / T brut |
| --- | ---: | ---: | ---: | ---: |
| Sans translation | 0,13805 | 0,005157 | 3,272 % | 2,676 % |
| AR du contexte | 0,13854 | 0,005290 | 3,488 % | 2,384 % |
| Flexible R20→P12 | 0,47574 | 0,212424 | 3,789 % | 2,844 % |
| Centres appris hors bloc | 0,16675 | non applicable | 3,070 % | 1,948 % |

La RMSE de la table est la racine de la **MSE équilibrée par dataset**, pas la
moyenne des RMSE. Les deux sens sont moyennés dans chaque source. Le produit
entre blocs estime une erreur de déplacement moyen pour un prédicteur fixé
hors source; il ne mesure ni toute la distance de lois ni une erreur de
forecast réel. Le contrôle par centres appris est descriptif et paie le bruit
de ces centres N32. Il peut donc avoir une RMSE empirique plus grande que la
prescription nulle, même si les moyennes populationnelles diffèrent.

Les intervalles source95 % descriptifs de MSE corrigée sont
[0,002658;0,009191] sans translation, [0,002555;0,009083] pour AR,
[0,002842;0,628202] pour flexible. L'AR ne fournit pas d'amélioration globale
de moyenne ou d'ED à greedy. La famille flexible préfixée est défavorable
globalement, sans réfuter toutes les translations contextuelles possibles.
Elle améliore ponctuellement la MSE corrigée dans **7/12 séries** et dans
les moyennes Electricity/Traffic/Weather; les trois London sont défavorables.
Sans London, MSE flexible0,000766 contre0,000977 sans translation, et ED/T
2,286 % contre2,660 %. Ces sensibilités, déjà prévues pour tous les datasets,
suggèrent un régime de transfert à examiner, pas un sous-panel confirmatoire.

L'audit **post-résultat** de la famille figée identifie une limite structurelle
de son terme J×|J| : London T000624/token4095, q50=0,000175 environ,
J=21,743 IQR, entraîne une prédiction jusqu'à455,489 IQR. Une caractéristique
atteint252 fois le maximum absolu rencontré à l'entraînement R20. Sa
contribution pondérée à la MSE flexible de cette fenêtre est2,47794 sur2,51100.
Les prédictions ne sont ni reclippées ni réajustées après observation.
Ce n'est pas un défaut d'alignement ou une preuve d'absence de dynamique du
niveau : c'est une extrapolation non bornée de la prescription choisie.
Tous les tokens et contextes, favorables ou non, figurent dans les CSV
`diagnostics/frozen_translation_*`. Le risque d'une queue rare peut dominer
une MSE malgré sa faible masse; une ED et une MSE ne pondèrent pas ces écarts
de la même manière. J identifie presque le token à contexte fixe : l'échec
de six caractéristiques n'établit pas une information au-delà du J exact.

![Comparaison commune des quatre explications](../../result/translation_shape_20261207T102337Z/figures/translation_shape_main.png)

### Résidu : le nul empirique change l'interprétation du score positif

| P12 strict22 : B recentré/T brut =1,9484 % | Réplications | Moyenne du nul | Quantile97,5 % | Fraction de queue ajustée |
| --- | ---: | ---: | ---: | ---: |
| Gaussien temporel | 399/fenêtre | 1,4700 % | 1,8160 % | 0,0075 |
| Résidus poolés | 399/fenêtre | 1,7542 % | 2,1726 % | 0,1500 |
| Résidus gloutons | 399/fenêtre | 1,8086 % | 2,2353 % | 0,1800 |

Une conclusion fondée seulement sur le nul gaussien aurait été trop favorable.
Les différences observé−moyenne nulle poolée/gloutonne valent0,1942/0,1398
point de T; ce sont des diagnostics exploratoires, pas des composantes de
forme sans biais. Le bootstrap source de B recentré/T donne[1,584;2,291] %,
qui ne traite pas la même incertitude que ces nuls conditionnels. On ne doit
pas juxtaposer un intervalle source positif et zéro pour conclure à une forme.
La normalisation propre B recentré/T recentré vaut1,9547 %, séparément.

Les399 répétitions donnent une résolution de queue1/400. La plage indicative
des rangs du quantile97,5 %, par approximation binomiale, est382..397;
pour le nul poolé du panel, cela correspond à2,133..2,367 % de T brut.
Le quantile n'est donc pas connu sans erreur Monte Carlo. Les deux sens et
les douze fenêtres produisent **399 valeurs du panel**, pas798 ou4788.

Le support tardif15..22 donne B recentré/T brut2,034 %, sous les quantiles
empiriques2,218/2,482 %. Sans chacun des quatre datasets, le résidu strict22
reste sous **les deux** seuils ajustés :1,658..2,093 % observé. Sans Traffic :
2,037 % contre2,409/2,396 %. Sans la fenêtre London T000624 :1,787 % contre
2,014/2,054 %. Toutes les sensibilités de retrait de série/dataset sont
exportées, avec les cas proches du nul. Le résultat P12 n'est pas sauvé par
la suppression d'un cas défavorable.

![Douze sources et contrôles empiriques](../../result/translation_shape_20261207T102337Z/figures/residual_vs_null_all_sources.png)

R20 fournit un signal secondaire **suggéré sous le seul nul poolé** : strict22
B recentré/T brut0,9185 % contre un quantile97,5 % de0,8269 %,4/20 sources
au-dessus; tardif0,7781 % contre0,8694 %,1/20 source. R20 a N64 et une autre
composition de séries : cette différence avec P12 ne peut pas être attribuée
seulement à N ou présentée comme une réplication prospective de forme. Le
contrôle R est réduit avant les effets à99 répétitions, une seule loi poolée,
pour donner priorité à P12 et à sa sensibilité de nuisance; sa queue est
grossière et l'absence de sensibilité gloutonne borne la conclusion.

### Nature : dispersion et covariance, avec contradiction londonienne

P12 strict22 : différence absolue q-pondérée d'écart-type0,03875 IQR;
contraste de covariance normalisé signé0,01669, intervalle source
[−0,00585;0,04701]; contraste de variance normalisé0,02975,
[−0,03528;0,08893]. Les quantiles97,5 % des nuls poolé/glouton sont
0,02555/0,02083 pour la covariance et0,12612/0,10953 pour la variance.
Ces diagnostics n'isolent donc pas une variation globale stable sur P12.
R20 strict22 a des produits bruts de différences de variances/covariances
positifs, avec intervalles source positifs; l'instabilité du panel P12 reste
visible. Les ratios normalisés sont descriptifs et ne deviennent pas des tests.

La fenêtre T000624, ID
`66d4c85877b852409ada5f3729c51c4cc1016152a3e96aa8fa6678147871dbe4`,
est conservée. Son **IQR=0,0442500008345**, recomputée depuis le contexte,
est positive et conforme au manifeste. Son score brut B vaut0,024908 au
bloc0 et0,003407 au bloc1; son score recentré0,062728/0,100728 selon le
bloc d'apprentissage. L'accord entre blocs est faible pour plusieurs moments.
Le token2078 est de masse non négligeable, q50=8,1453 %, J=0,02154 IQR.
Sa contribution à la différence de variance par rapport à greedy passe de
+0,28425 à−0,38097 IQR². Son écart-type moyen passe de1,1760 à0,7103 IQR;
greedy évolue en sens opposé,0,7555 à1,2138. Son maximum sauvegardé est0,975,
soit21,74 IQR au-dessus du dernier contexte. Les trajectoires restent finies,
les tokens/valeurs alignés et les empreintes exactes.

L'audit ciblé des tokens bruts retrouve le bin supérieur4095 dans7/32 chemins
de2078 au bloc0 contre1/32 au bloc1, aux pas20..22. Greedy en a4/32 contre7/32.
Ces événements de queue expliquent descriptivement l'instabilité de dispersion;
ils ne démontrent ni corruption ni une différence populationnelle de loi.
Sans cette série, le produit brut de covariance du panel passe de−0,03912
à+0,000104 IQR⁴, celui des variances de−0,29132 à+0,000200. La sensibilité
est quantifiée, pas utilisée pour retirer la série de la conclusion principale.

![Deux blocs, tous les chemins du token2078](../../result/translation_shape_20261207T102337Z/figures/london_token2078_all_saved_paths.png)

Après standardisation, P12 donne B/T standardisé1,6675 %, sous les seuils
de forme commune à localisation/échelle près1,9577 % (poolé) et2,1824 %
(glouton),199 répétitions/fenêtre. Aucun cas P12 ne franchit les deux nuls.
Le plancher0,01 IQR n'est actif dans aucune coordonnée P12;0,02 affecte
0,432 % des coordonnées en moyenne. R20 en a environ1,043 % à0,01, avec
des sources jusqu'à23,625 % : sa standardisation est plus sensible au plancher.
La dépendance temporelle ou une forme marginale résiduelle reste indéterminée;
aucune conclusion de copule n'est justifiée.

### Puissance : limitation mesurée de ce dessin, pas preuve d'absence

Sept scénarios fixés,199 répétitions chacun, mêmes q50/N32 que la première
fenêtre P12 choisie par ordre du protocole, sans sélection sur ses effets.
Sous translation gaussienne connue,3/199 dépassent le quantile97,5 %
strict22, soit1,51 %, Wilson95 %[0,51;4,34] %. Les alternatives de changement
d'échelle amplitude0,25/0,50 donnent seulement4,02/4,52 % de dépassements;
covariance à marges égales0,30/0,60 :0/199 dans chaque cas, borne Wilson
supérieure1,89 %; mélange t5 aux mêmes deux premiers moments0,50/1,00 :
3,02/5,03 %. Une alternative connue ne garantit donc pas que ce score unilatéral
et ces poids q puissent la distinguer avec N32. Les diagnostics de moments
préfixés sont aussi exportés; le contraste de covariance normalisé détecte
37,19 % du changement d'échelle0,50, mais0/199 des deux scénarios de covariance.
Ce contrôle décrit la faible puissance dans **ces scénarios seulement**.
Ni une garantie de typeI pour la vraie loi Chronos, ni une borne de puissance
universelle, ni une absence d'effet appréciable n'en découle.

![TypeI et puissance dans les modèles connus](../../result/translation_shape_20261207T102337Z/figures/known_model_typeI_power.png)

### Partitions : résolution brute reproduite, rétention de forme non établie

| P12 strict22 K9 | B brut/T brut | Rétention brute U | B recentré/T brut | Perte de regroupement recentrée/T brut |
| --- | ---: | ---: | ---: | ---: |
| Top-probabilité + résidu | 0,5792 % | 21,64 % | 1,0845 % | 0,8640 % |
| Quantiles numériques | 2,3136 % | 86,45 % | 0,9786 % | 0,9698 % |
| DP numérique | 2,5373 % | 94,81 % | 0,7875 % | 1,1609 % |

La dépendance complète brute U vaut2,6763 % de T, contre2,6486 % avec
l'estimateur croisé historique. Les rétentions historiques22,61/87,78/94,23 %
emploient l'autre convention. Les192 matrices brutes comparées à **convention
identique** reproduisent à1,98×10⁻⁹ près; ces écarts entre tables sont donc
des écarts d'estimateur, pas une réécriture du passé. Sur R20/U, rétentions
15,70/90,71/90,55 %. Aucun gain computationnel ne résulte de ces références
exhaustives à K fixé.

Les pertes recentrées sont publiées en valeur absolue, mais **les ratios de
rétention résiduelle P12 sont suspendus** : le B complet n'est pas discernable
du bruit. Le contraste quantiles−top recentré vaut−0,1059 point de T, contre
une moyenne de bruit de−0,1851/−0,1898 point; il ne dépasse pas les seuils
poolé/glouton. Les groupes conservent aussi des fluctuations artificielles
de centres. On ne revendique donc ni supériorité numérique pour la forme
ni une décomposition additive « B brut−B recentré = effet moyen ».

### SGA : absence de jointure exploitable, pas absence de complémentarité

L'inventaire de974 CSV trouve17 tables pertinentes,326 IDs avec SGA et334
avec MASE. Aucune des32 fenêtres P12/R20 ne recouvre ces IDs. Une extension
contrôle aussi les cinq références C5 : **0/37 fenêtres avec SGA ou MASE**,
0 après jointure, aucune erreur de lecture. Les deux audits sont conservés;
temps total114,50s, inférieur aux30min. Les champs absents sont exportés
fenêtre par fenêtre. Pas de jointure par seul ID de série, de forecast de
substitution ou de calcul de rang/NEAURC sur d'autres fenêtres. La
complémentarité SGA reste non mesurable ici, sans nouvelle collecte.

## Reproductibilité et clôture

Les trajectoires historiques sont seulement lues.32 sources/166400 chemins,
50 tokens positifs partout;0 nouvel appel Chronos,0 téléchargement,0 changement
de dépendance,0 opération Git d'écriture. La collecte H1 facultative n'est pas
réanalysée : N20 et support non exhaustif ne lèveraient pas l'ambiguïté primaire
de forme; sa distinction candidats probables/extrêmes reste dans les références.
Cette réduction de priorité est consignée avant les effets, pas décidée pour
effacer un résultat négatif. Aucun benchmark de prévision, efficacité ou CPD
n'est relancé.

Les100 checkpoints de calibration contiennent23100 réplications nulles
(P:14364 centrales+4776 localisation/échelle; R:1980+1980). Les1393 répétitions
de scénarios connus portent le total à24493 expériences simulées, distinctes
des tirages Chronos. Centres et écarts-types sont réestimés à chaque fois.
Les contrôles même-token appariés restent N16/P etN32/R; leur synthèse
mentionne explicitement leur portée par paire. Graines, runtime, bloc de
nuisance, effectifs et q exacts sont conservés.

La reproduction indépendante passe **2312 contrôles**, erreur maximale
1,78×10⁻¹⁵ : chaque matrice énergétique est rescorrée, les deux recentrages
et deux supports de chaque source repartent des chemins bruts, les deux
premières répétitions de chaque nul sont régénérées depuis leurs graines.
Cela ne prétend pas refaire les399 tirages de chaque calibration.
`reproduction/receipt.json` décrit la portée et les tolérances.

Le noyau de distances utilise des lignes bornées; une optimisation triangulaire
après microbenchmark évite de calculer deux fois les mêmes blocs. Les tests
littéraux protègent blocs partiels, symétrie, facteurs ED, auto-paires,
translations communes/permutations cohérentes, K1/Kcomplet, mélanges exacts,
labels entiers/q positifs, signe, apprentissage/évaluation disjoints,
standardisation et planchers, fuites de séries, N insuffisant, IQR/variance
nuls, NaN et checkpoints incomplets. La calibration P initiale emploie le
noyau antérieur; sa reproduction avec le noyau triangulaire confirme la parité.

**Aucun défaut scientifique hérité confirmé.** Deux défauts de développement
du nouveau code ont des reproducteurs et régressions : diffusion d'une
translation synthétique22D sur les mauvais axes; normalisation float32 avant
une comparaison de probabilités trop stricte (écart8,94×10⁻⁹ sur le
reproducteur). Ils sont corrigés avant la production concernée, sans modifier
les poids/chemins/résultats historiques. Un échec initial de fixture plaçait
les références temporaires hors ROOT; seule la fixture a été corrigée,
sans assouplir les gardes de chemin. Journaux de défauts et de tests conservés.
Un troisième défaut du **nouvel export de revue v1**, découvert avant le
handout, affichait une rétention résiduelle de panel lorsque seul le score
complet dépassait son nul, sans exiger celui des groupes. Le cas R20 quantile
affichait35,93 % alors que B_groupes/T=0,3300 % restait sous son seuil0,3355 %.
Le test de régression et `review_v2/` corrigent cette éligibilité et suspendent
les ratios R20 quantile/top. La v1 est conservée. Les tables de scores,
nuls, moments et puissance sont identiques octet pour octet; aucun résultat
historique ni verdict P12 n'est changé. `active_review.json` désigne la v2.
La suite intermédiaire passe526 tests en235,25s, avec une publication Windows
retentée avec succès, puis530 tests en116,90s sans avertissement. Les cinq
tests d'intégration ciblés passent après la correction d'éligibilité. Le reçu
de la suite clôturée confirme **531 tests passés en82,56s**, sans avertissement.
Après la maintenance de priorité documentaire, les **13 tests du handout
passent séparément en 6,30 s**. La suite complète n'est pas revendiquée comme
réexécutée après ces changements de navigation et de mise en page.

Les nouveaux artefacts sont ignorés sous la racine. Le ZIP compact fournit
matrices brutes/centrées, q/labels, diagnostics, calibrations, splits et journal
des défauts; **aucune trajectoire brute**. Les CSV par source/support/méthode,
la figure principale, les commandes de reproduction et les reçus de
préservation/temps/livraison complètent ce dossier. Le handout est généré par
le script officiel, avec contrôle des liens, empreintes, contenu et taille.
L'export actif est `review_assets_v3/` : il reprend les mêmes résultats de
`review_v2/`, inclut les deux reçus de pause et améliore les espacements de la
note d'une page. Les exports v1/v2 sont préservés. L'audit final de préservation
contrôle 95699 fichiers historiques (2 796 954 514 octets) sans changement de
taille/mtime, et les 325 sources suivies à l'entrée : 315 sont identiques
octet pour octet, dix sont les mises à jour documentaires/maintenance déclarées.
L'inventaire historique taille/mtime et les empreintes de sources sont vérifiés
à sortie; il ne constitue pas une nouvelle relecture cryptographique de2,80Go
d'artefacts historiques. Les lecteurs bruts ont, eux, revérifié les checksums
des64 objets de référence utilisés. Détails définitifs : `complete.json`,
`delivery_verification.json`, `GIT_HANDOFF.md` sous la racine.

Branchemain, HEAD pré-commit chercheur
`5612efb6812bdd9ccceeb375cd356e75d828f05e`, initialement propre. Codex édite
le worktree seulement; le nouveau SHA reste inconnu tant que le chercheur
n'a pas committé. Le handoff Git donne le statut exact, chaque chemin/motif,
les fichiers à laisser ignorés et des commandes sélectives proposées uniquement.

| Conclusion | Niveau de preuve |
| --- | --- |
| Valeurs mesurées, contrôles, faible puissance et extrapolation de la famille figée | observé dans ce panel et les modèles simulés |
| Possibilité de transfert de la translation flexible hors London; résidu R20 sous nul poolé | suggéré, rétrospectif, pas une validation de régime |
| Structure de forme transférable, importance pratique et gain de forecasting/coût | hypothèse, non établis |
| Un B recentré positif suffirait à prouver la forme; brut−recentré serait une décomposition ED | réfuté par les contrôles et les estimands distincts |
| Translation pure ou absence d'effet appréciable sur P12 | non établies, puissance limitée |

## Une seule prochaine expérience bornée — non exécutée

**Dimensionnement de puissance hors ligne,90 minutes maximum,0 appel Chronos.**
Reprendre les alternatives et poids q50 figés, sur deux contextes choisis par
ordre du manifeste (pas par effet favorable), comparer N32/64/128 et les
diagnostics énergétiques/momentiels, avec nouveaux nuls indépendants et
incertitude Monte Carlo. Conserver les queues et prédictions non bornées du
modèle flexible comme limites explicites, sans retoucher les résultats présents.
Falsificateur pour autoriser une collecte de forme : si même N128 ne permet
pas80 % de puissance sur les alternatives graduées déjà définies, le protocole
ne justifie pas cette collecte. Un éventuel résultat favorable motive ensuite
une validation prospective; il ne la remplace pas. **Approbation explicite du
chercheur requise pour cette prochaine expérience; aucun lancement ici. STOP.**
