# FPA spécialisée et SGA : prédiction du risque réel, 7 décembre 2026

La FPA spécialisée seule obtient une AURC de **0,896540 contre 0,977178 pour SGA** sur 64 nouvelles sources : réduction de 8,25 %, IC bootstrap conditionnel de la différence [−0,16621 ; −0,00222]. C'est un contraste secondaire préspécifié favorable, pas la réussite du critère principal. La combinaison choisie sur validation atteint 0,861999, mais son avantage sur le passif sélectionné (0,935994) reste incertain : différence −0,073994, IC [−0,16285 ; +0,01172], deux datasets favorables sur quatre. **La valeur incrémentale au-delà des contrôles passifs et l'attribution au forçage ne sont pas établies.** L'égalité des coûts n'intervient dans aucun de ces critères.

La SD naturelle seule atteint 0,856106, meilleure que la combinaison sur ce test. La variance entre groupes passive brute atteint même 0,849095 ; ce classement constaté après révélation ne remplace aucun candidat primaire. Le modèle conventionnel sans acquisition supplémentaire atteint 0,861254. Battre SGA n'établit donc pas une nouvelle information inaccessible aux méthodes passives.

## 1. Périmètre et preuves

Campagne unique autorisée de huit heures, démarrée le 7 décembre à 18:26:51 UTC. Aucun téléchargement, installation, cloud, fine-tuning, nouveau checkpoint ou Git d'écriture. Les pauses de limite Codex sont exclues uniquement lorsqu'aucun calcul ne tournait : **1 360,945 s** vérifiées après la fin du pipeline, avec marge conservatrice de 120 s. Tout calcul en arrière-plan reste comptabilisé. Plafonds modèle 18 000 s, travail actif 9 000 s, clôture 1 800 s et nouveaux artefacts 2 Gio ; décompte final dans le ledger livré.

Racine locale : `result/sga_risk_night_20261207T182651Z/`. Le prompt exact, les états d'entrée, sources gelées, amendements datés, tentatives échouées et reçus sont conservés. [Reproduction et inventaire des livrables](../../result/sga_risk_night_20261207T182651Z/REPRODUCE.md), [handoff Git exact](../../result/sga_risk_night_20261207T182651Z/GIT_HANDOFF.md), [temps final](../../result/sga_risk_night_20261207T182651Z/time_ledger.json). Les résultats de cette campagne sont distincts des campagnes historiques déjà committées par le chercheur.

## 2. Cible et protocole gelé

Checkpoint local Chronos-T5-mini `bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, CPU quatre threads, contexte 512, horizon 32, fork sur le premier token généré b=0. Politique effective **q50** : masque valide, température 1, top-k 50 avec ex aequo, top-p 1. La probabilité non tronquée `p_sel` est exportée séparément. Il s'agit d'une intervention sur la génération, pas sur l'historique.

Pour chaque fenêtre, le forecast f est la moyenne d'un ensemble naturel N60 fixé avant les tirages de scoring. Les 112 forecasts de développement sont les forecasts historiques exacts, vérifiés par hash ; les 64 forecasts de test sont nouveaux et communs à toutes les méthodes. Les scores ne changent jamais f. On définit Z(z)=mean(|z−f|)/d(x), L=Z(y réel). Le dénominateur MASE vient uniquement du contexte : lag London 48, électricité/traffic/pedestrian 24, Weather 1 ; contexte dégénéré rejeté avant accès au futur, sans plancher artificiel de la perte. Le plancher saisonnier SGA 1e−4 reste sa convention distincte. MAE/IQR et suffixe strict 1..31 sont secondaires.

Le risque conditionnel optimal est E_réel[L | informations disponibles] : à couverture fixée, accepter les plus petites espérances minimise la perte moyenne acceptée. Une calibration quadratique de la **perte brute**, sans transformation logarithmique, vise cette quantité. Le risque sous q50, la variance des trajectoires et l'erreur Monte Carlo ne sont pas le risque réel.

Développement : 80 sources train, 32 validation, une fenêtre/source, quatre datasets historiques. Test : **64 nouveaux IDs originaux**, 16 chacun London, électricité, traffic et Weather, zéro recouvrement connu avec 595 identités exclues, aucun doublon de contexte. Les sources, origines et exclusions sont choisies par métadonnées et contexte, sans contrôle de qualité sur le futur. Il reste une possible corrélation entre canaux et une exposition inconnue au préentraînement. Les fenêtres partagent l'ancrage calendaire historique : nouveau test par sources, pas nouveau régime temporel.

Répartition train London/électricité/traffic/pedestrian : 20/20/21/19 ; validation 8/8/10/6. Weather ne sert pas au fit ni à la sélection, et remplace pedestrian dans le test. Les anciennes performances Weather restent exploratoires et ne sont pas un nouveau test aveugle au niveau du choix du domaine. Les moyennes MASE sont 1,27460 en train, 0,39875 en validation, 0,93327 en test ; maxima 7,27604/0,90995/2,57777. Aucun outlier de perte n'est retiré. Ce changement de mélange et de distribution de pertes limite la stabilité du choix sur 32 validations.

L'inventaire scientifique et le panel ont été figés à 18:42:16 UTC, avant 45 min ; le reçu récapitulatif a été écrit plus tard. Le pilote de coûts porte sur quatre sources train, jamais sur les nouvelles pertes. Il a motivé N64 plutôt que N32 par précision Monte Carlo et débit, sans recherche de meilleure performance. Une seule politique d'acquisition : DP numérique pondérée K5, pas de recherche de K ni d'allocation adaptative. Chaque groupe est tiré exactement via q_i/q_g, puis continuation sur son vrai préfixe, sans centroïde de substitution.

Deux blocs indépendants de 64 chemins/groupe donnent **640 chemins forcés**, opposés à deux blocs naturels indépendants de 320, soit **640 chemins passifs supplémentaires**. Le N60 commun n'entre pas dans ces blocs. Tous les groupes sont acquis. Les 41 110 graines historiques effectives recensées ont été confrontées aux nouvelles graines : zéro alias connu ; cela prévient la duplication connue, sans prouver à soi seul l'indépendance statistique du PRNG.

Les objets finalisés conservent tokens int64, trajectoires numériques, contexte/échelle, identités/graines/politique, logits de première position, p_sel/q50, entropies authentiques, hashes et coûts. Pas d'activations ni de tous les logits intermédiaires sauvegardés ; replay local possible. Analyse uniquement après finalisation atomique et vérification des snapshots. Les parités de conditionnement/cache et de logits sont testées ; aucune optimisation supposée n'est créditée comme gain de débit sans mesure.

## 3. Estimateurs : ce qui est identifiable

Avec les masses exactes q_g, m_g=E_q[Z | G=g], r_q=Σq_g m_g, B=Σq_g(m_g−r_q)², T=Var_q(Z), S=B/T. La loi de variance totale donne T=W+B. **r_q est aussi la cible du MC naturel indépendant** ; le forçage peut changer sa précision, pas rendre cette espérance intrinsèquement inaccessible au passif. S dépend du groupement et n'est pas une mesure d'épistémique.

Les deux blocs indépendants donnent l'estimateur B̂=Σq_g m̂_gA m̂_gB−(Σq_g m̂_gA)(Σq_g m̂_gB), sans biais conditionnellement au forecast et au partitionnement. Ŵ utilise les variances intra-groupes échantillonnales ; T̂=Ŵ+B̂ est compatible. Les valeurs négatives de B̂ restent dans les exports et les features. Le ratio Ŝ n'est pas déclaré sans biais, peut sortir de [0,1] et reste indéfini si le dénominateur est trop petit.

Le contrôle passif utilise les vrais tokens de premier pas. Pour une référence t fixée par le N60 avant les blocs supplémentaires : m̂_g=t+mean[1(G=g)(Z−t)/q_g]. Son espérance conditionnelle est m_g, sa somme pondérée est la moyenne naturelle et les produits inter-blocs estiment B sans biais. Les strates absentes ne sont pas renormalisées ; elles contribuent selon l'estimateur HT, sans prétendre avoir une moyenne observée. La version HT non centrée est conservée comme diagnostic distinct. La référence t n'est pas un ajustement sur les nouvelles pertes.

Les features principales FPA sont seulement r_q et B signé, en MASE et MASE². Le support H32 inclut légitimement le token forcé pour la perte ; il n'est jamais présenté comme une mesure de propagation post-fork. Le suffixe 1..31 et le premier pas sont exportés séparément. Aucune nouvelle expérience de forme, recentrage de trajectoire, propagation, topologie, attaque ou rare-events. Aucun ED/W1 utilisé ici ; la correction Gram précédente reste distincte.

## 4. SGA et calibrations comparables

[SGA, Hu et al.](https://arxiv.org/abs/2609.28582) est évalué avec le port auteur épinglé `03d8133912c4e5c813cae084ca5f5358d7e5a206` : trois graphes K20, tranches 4, seuil DTW/longueur 0,25, alpha 0,1, fusion et parents uniques vérifiés, entropie top20 renormalisée sur les **vrais chemins naturels**. Les logits greedy ne remplacent pas ces entropies. Les quatre fixtures auteur concordent à 2,85e−13 près. H32/q50/N60 constituent une adaptation, pas une reproduction des 27 datasets et de tout le benchmark publié.

Le SGA renforcé moyenne 35 graphes K20 : trois initiaux et 32 sur les 640 chemins naturels disjoints. Les entropies sont obtenues par replay authentique. Les graphes, l'encodage, le replay et le stockage sont chronométrés.

Seize modèles ridge compacts : calibrations SGA/SGA fort, FPA2, SGA+FPA3, SD/plugin/MC1, groupes passifs2, conventionnel5 et extensions7, combinaison9, contrôle passif9. Le conventionnel5 contient SGA, plugin-risk, SD, ratio saisonnier/IQR et tendance/IQR ; les variantes fortes remplacent SGA par SGA35. La combinaison9 ajoute au socle fort r_q MC, variance MC et les deux features FPA ; le contrôle9 utilise des features passives à la place. Toutes les listes sont dans le manifeste et les exports.

Préprocessing train uniquement : médiane/IQR, fallback écart-type ou 1, indicateurs manquants fixés, borne z=8, intercept non pénalisé ; MASE réelle jamais tronquée. Grille λ={0,1 ; 1 ; 10 ; 100}, choisie par MSE de validation brute, règle de risque prédit non négatif fixée auparavant ; prédictions non tronquées aussi exportées. Les indicateurs doublent le nombre de colonnes nominales mais leur rang effectif et les degrés de liberté ridge sont fournis, sans prétendre à des capacités effectives strictement égales. Deux combinaisons de rangs utilisent seulement les CDF train, sans rangs transductifs sur le test.

Sélection sur AURC validation : candidat primaire `combo`, passif `plugin_cal`, SGA `sga`, FPA seule `fpa_rq_full`. Le passif à sept features apparié est `conv_group`. Ces choix et les 16 modèles sont verrouillés avant test. **Prédictions hashées à 21:15:56 UTC ; première extraction des futurs réels à 21:16:00 UTC.** Aucun fit, sélection ou augmentation d'effectif après cette extraction. Les refits de reproduction restent numériques et ne changent aucun choix.

## 5. Benchmark prospectif

Toutes les pertes, 28 scores, prévisions/préprocessing, identités et hashes sont exportés dans le [benchmark par fenêtre](../../result/sga_risk_night_20261207T182651Z/review_assets/task_risk_benchmark_per_window.csv). Les chiffres ci-dessous sont pooled ; une AURC plus petite est meilleure. Le coût est une reconstruction des composants mesurés par méthode, en secondes/fenêtre ; ce n'est pas une exécution autonome chronométrée de chaque méthode.

| Méthode | AURC | NEAURC | AURC macro égale/dataset | Chemins | s/fenêtre |
|---|---:|---:|---:|---:|---:|
| SGA 3×K20 | 0,977178 | 1,163140 | 0,895132 | 60 | 3,220 |
| SGA renforcé 35×K20 | 0,970231 | 1,143765 | 0,884735 | 700 | 31,740 |
| FPA r_q | 0,896540 | 0,938239 | 0,853357 | 700 | 17,926 |
| FPA calibrée2 | 0,896379 | 0,937788 | 0,854574 | 700 | 17,926 |
| Combinaison primaire9 | 0,861999 | 0,841903 | 0,821304 | 1 340 | 47,631 |
| Passif choisi : plugin calibré1 | 0,935994 | 1,048276 | 0,853753 | 60 | 2,039 |
| MC naturel indépendant | 0,916062 | 0,992686 | 0,849995 | 700 | 17,941 |
| Conventionnel5 sans chemins supplémentaires | 0,861254 | 0,839824 | 0,829303 | 60 | voir export |
| Conventionnel + FPA7 | 0,863371 | 0,845728 | 0,825507 | 700 | 19,112 |
| Conventionnel + groupes passifs7 | 0,864356 | 0,848477 | 0,830259 | 700 | 19,134 |
| Contrôle passif9 | 0,864526 | 0,848951 | 0,829303 | 700 | 31,752 |
| SD naturelle seule, descriptive | 0,856106 | 0,825468 | 0,811977 | 60 | 2,039 |
| B passif brut, descriptif | 0,849095 | 0,805912 | voir export | 700 | voir export |

SGA calibré conserve ici exactement son classement brut : AURC 0,977178 ; sa RMSE de risque est 1,003982, contre 0,615314 pour FPA2, 0,637261 pour plugin calibré et 0,610504 pour SD calibrée. La RMSE de r_q brut est 0,704545 contre 0,705179 pour MC indépendant. L'amélioration du classement n'est pas une amélioration du forecast commun.

Risk@25/50/75 : SGA 0,924613/0,907520/0,901876 ; FPA r_q 0,844408/0,880947/0,920700 ; combinaison 0,929410/0,866454/0,907455. Aucune dominance à toutes les couvertures. Spearman pooled : SGA 0,1491, FPA 0,2158, MC 0,2198, SD 0,2594. Les meilleures corrélations ne garantissent pas la meilleure AURC.

![Courbes de risque](../../result/sga_risk_night_20261207T182651Z/review_assets/task_risk_coverage.png)

## 6. Différences appariées et portée statistique

Convention trapézoïdale sur couvertures 1/n..1 ; risque attendu sous permutation des ex aequo. Oracle et random utilisent la même intégration, NEAURC peut dépasser 1 ; dénominateur nul => indéfini. Les IC sont des percentiles de **1 999 bootstraps appariés par ID original à l'intérieur de chaque dataset fixé**, modèles et sélection maintenus fixes. Aucun chemin ou bootstrap de pool n'est traité comme nouvelle source. Les huit contrastes sont préspécifiés ; seul le premier est primaire. Les IC secondaires ne sont pas simultanés et les résultats proches de zéro sont fragiles à la multiplicité et aux corrélations de canaux.

| Contraste | ΔAURC candidat−contrôle | IC95 conditionnel | Réduction relative | Datasets favorables |
|---|---:|---|---:|---:|
| **Primaire : combo / plugin calibré** | −0,073994 | [−0,162847 ; +0,011722] | 7,91 % | 2/4 |
| Combo / SGA choisi | −0,115179 | [−0,210396 ; −0,014109] | 11,79 % | 3/4 |
| FPA seule / SGA choisi | −0,080638 | [−0,166211 ; −0,002220] | 8,25 % | 3/4 |
| FPA2 / SGA calibré1 | −0,080799 | [−0,167278 ; −0,001860] | 8,27 % | 3/4 |
| FPA7 / passif7 apparié | −0,000986 | [−0,005666 ; +0,002578] | 0,11 % | 3/4 |
| FPA2 / groupes passifs2 | −0,022892 | [−0,079380 ; +0,007254] | 2,49 % | 1/4 |
| SGA+FPA3 / SGA calibré1 | −0,030952 | [−0,082785 ; +0,004629] | 3,17 % | 3/4 |

Le contraste brut FPA/SGA répliqué comme diagnostic a le même effet, un autre seed bootstrap préfixé et un IC légèrement différent ; ce n'est pas une nouvelle preuve indépendante. Critère pratique préfixé : ≥5 %, IC supérieur <0 et majorité de datasets, au moins 40 sources/four datasets/8 sources chacun. La taille est adéquate selon cette règle, mais ne supprime pas les limites d'inférence. Le primaire échoue aux deux derniers critères de gain, sans être une preuve de gain nul. Le contraste FPA seule/SGA satisfait la règle sur ce panel, avec portée secondaire.

| Dataset (n=16) | SGA | FPA r_q | Combo | Plugin calibré | SD |
|---|---:|---:|---:|---:|---:|
| Électricité | 0,693125 | 0,829833 | 0,774340 | 0,732279 | 0,718328 |
| London | 0,923035 | 0,853014 | 0,825000 | 0,863773 | 0,882771 |
| Traffic | 1,267885 | 1,116982 | 1,046943 | 1,190775 | 1,032575 |
| Weather | 0,696483 | 0,613600 | 0,638936 | 0,628185 | 0,614233 |

Le gain FPA contre SGA ne vient pas uniquement de la séparation entre datasets : trois directions intra-dataset favorables, échec net en électricité. La macro AURC reste favorable contre SGA, mais le MC naturel a une macro AURC légèrement meilleure que FPA r_q. Les retraits de chaque source/dataset et les **64 reclassifications**, favorables ou défavorables, sont tous exportés ; aucune suppression influente ni exemple sélectionné ne modifie l'analyse.

Pour le primaire, les Δ après retrait d'une source vont de −0,07798 à −0,02718 ; après retrait d'un dataset, de −0,09636 à −0,00976. Ces effets restent orientés favorablement mais ne rendent pas l'IC primaire concluant ; certaines sources influencent fortement l'amplitude. Le contrôle des bornes train montre zéro feature manquante. Pour `combo`, six cellules de cinq fenêtres atteignent la borne z préfixée, avec z non borné maximal 59,76 ; deux prédictions linéaires négatives sont ramenées à zéro selon la règle gelée, sans toucher les pertes réelles. Les features de FPA2 et SGA1 ne rencontrent pas cette borne. Les tableaux de frontières, pertes et sensibilité exposent toutes ces valeurs ; aucune règle n'a été retouchée.

## 7. Spécialisation, précision et limites structurelles

Sur test, la moyenne de r_q vaut 0,48398 contre 0,48265 pour MC. Médiane SE conditionnelle de r_q : FPA 0,00753, MC 0,00684. La différence standardisée entre les deux estimateurs a moyenne −0,0032 et écart-type 1,0486 : diagnostic de cohérence, pas test de calibration de la loi réelle. Les estimateurs FPA et MC visent la même quantité ; l'allocation égale par groupe n'améliore pas systématiquement la précision du risque marginal.

Corrélations de rang descriptives entre scores : SGA/FPA r_q 0,7554, FPA/MC r_q 0,99693, FPA/SD 0,95366 ; les B forcé/passif donnent 0,49794. La quasi-colinéarité du risque marginal FPA/MC explique pourquoi dépasser SGA n'établit pas une information conditionnelle supplémentaire. La moyenne du risque q50 (0,48398) est inférieure à la moyenne réalisée (0,93327) sur ce panel ; cela suggère un défaut de calibration de distribution, sans identifier l'espérance réelle de chaque source à partir d'une seule observation.

La médiane Ŝ_loss est 0,01581, moyenne 0,02541 ; elle doit être lue comme ratio estimé bruité, pas décomposition exacte par fenêtre. Les B négatifs sont conservés. Neuf fenêtres sur 64 ont au moins un groupe absent dans un bloc naturel ; masse manquante maximale 0,02026, avec HT toujours à cible inchangée. Le forçage assure ici la représentation des strates, mais le benchmark ne démontre pas que cette couverture apporte un gain réel au-delà du passif. Il n'y a pas de grande référence indépendante estimant exactement B sur chacune des fenêtres : sa précision individuelle n'est pas garantie par les IC sur les sources.

Le faible effet entre groupes de premier token, le caractère essentiellement marginal de r_q et la différence entre loi q50 et futur réel limitent structurellement le score actuel. Plus de tirages réduit du bruit Monte Carlo, pas nécessairement un défaut de calibration de la loi générative. Les bins de calibration et les RMSE exposent ce point ; une seule réalisation réelle par source ne permet pas de mesurer sa véritable espérance conditionnelle.

Les six régimes sont **tous** publiés, seuils médianes train fixés avant test, sans refit. Pour combo contre plugin calibré : ratio saisonnier/IQR bas n26 Δ=+0,01060, haut n38 Δ=−0,04285 ; tendance/IQR basse n30 Δ=−0,17297, haute n34 Δ=+0,02957 ; SD/MASE basse n34 Δ=−0,13792, haute n30 Δ=−0,03215. **Suggested** : intérêt possible dans les contextes de tendance basse et de dispersion faible, échec dans les autres régimes ; leur composition en datasets est déséquilibrée. Ce sont des pistes descriptives, sans tests simultanés ni spécialisation validée.

Le premier pas et le suffixe strict sont fournis dans le tableau dédié ; 32L_full=L_premier+31L_post est vérifiée numériquement. Une différence d'AURC entre cibles full/post ne quantifie pas une contribution causale additive du premier pas. Aucune conclusion de propagation temporelle n'est tirée de ce benchmark de risque.

## 8. Coûts et attribution

Processus modèle mesurés : pilote 55,795 s, développement 5 873,290 s, test 3 079,832 s, soit **9 008,918 s (2,50 h)**, sous le plafond de cinq heures. Total **230 400 nouvelles trajectoires** : pilote 1 280, développement 143 360, test 85 760 ; les forecasts historiques réutilisés ne sont pas de nouvelles inférences. Cela représente 7 372 800 coordonnées numériques stockées, dont les coordonnées imposées ; ce n'est pas le nombre de passes réseau. Pic mémoire du job modèle d'environ 1,70 Go selon le superviseur, pas une mesure séparée du RSS de chaque méthode.

Les 64 fenêtres test coûtent ensemble **3 054,743 s** jusqu'à finalisation atomique, contre 3 079,832 s pour le processus complet. La somme des composants intra-fenêtre vaut 3 024,150 s ; résidu publication/parité/overhead non séparé 30,593 s. L'initialisation est amortie une fois. Le coût du forecast commun, de q/logits, de l'allocation, des deux bras, des entropies/replays, graphes, features et scoring est décrit dans les exports ; le fit des calibrateurs est séparé. Le stockage et la validation ne disparaissent pas du chronométrage global.

Pour la combinaison, 1 340 chemins contre 60 pour SGA et le plugin calibré, environ 47,631 s/fenêtre contre 3,220 et 2,039. Pour l'ablation appariée, FPA7 et passif7 utilisent chacun 700 chemins et coûtent environ 19,112/19,134 s en reconstruction ; leur écart AURC presque nul ne démontre ni supériorité ni équivalence. Le SGA renforcé et les contrôles9 partagent les mêmes 640 tirages naturels, comptés une seule fois dans chaque méthode. Le choix primaire autorise le surcoût, mais son gain n'est pas établi statistiquement. Aucun contrôle end-to-end réellement égalisé en temps : **efficacité non établie**, sans transformer le coût en critère de succès scientifique.

![Gain, coût et datasets](../../result/sga_risk_night_20261207T182651Z/review_assets/task_risk_gain_and_cost.png)

## 9. Défaut confirmé, corrections et impact historique

Le calcul naïf E[A B]−E[A]E[B] peut perdre un signal de variance 0,25 à un niveau commun 1e8. Reproducer conservé ; le correctif retire une origine commune à chaque bloc avant les produits, opération algébriquement identique. Correction du nouveau module et de `chronos_methodological.variance_components`, avec régressions sur grand offset. Les estimations signées restent signées. Aucun problème de loi d'échantillonnage ou de conditionnement n'a été confirmé.

Audit dédié des **320 fenêtres H1 / 960 positions** : reproduction des anciennes features à 1e−16, variation maximale des B 1,10e−14, variation des prédictions 2,09e−14. AURC interne 0,6530480401010667 et Weather 0,7306863059503149 du modèle historique concerné **identiques**. Le proxy task_numeric historique n'utilise pas cette variance et reste inchangé. Aucun résultat historique réécrit. Ces métriques sont celles du modèle audité, pas celles du nouveau benchmark.

L'acquisition développement v1 était déjà chargée lors de la stabilisation : sources exactes et manifeste originaux sauvegardés ; revue autoritative stable v2 sur les deux panels, test v2. Le changement de contrôle passif HT/CV est un amendement méthodologique explicite, distinct d'une simple correction d'arrondi ; il est gelé avant calibration et test. Sur développement le changement passif atteint 0,5153, ce qui justifie de ne pas mélanger les deux définitions. La modification numérique pure de B forcé est ≤3,56e−15. Les diagnostics d'acquisition ne sont jamais silencieusement écrasés par les features de revue.

Deux échecs techniques conservés et comptés : première préparation historique expirée après 240 s, remplacée par lecture des seuls trois ensembles naturels authentiques ; première lecture d'audit scalaire expirée après 600 s, puis reprise par checkpoints. Un lancement des tests handout a visé le mauvais sous-dossier et n'a exécuté aucun test ; il est conservé comme échec de commande, puis corrigé. Aucun résultat négatif n'a déclenché un arrêt ou une recollecte.

## 10. Vérifications, reproduction et livraison

**567 tests offline passent en 273,73 s**, cinq warnings de retry de publication atomique Windows. Ils ne nécessitent ni modèle préentraîné ni réseau. Les tests ciblés couvrent mélange exact, HT/strates absentes, variance inter-blocs, grands offsets, labels/dtypes, loss/lag, parité, fuite de cible, préprocessing train et verrouillage. Les 13 tests handout sont relancés après la priorité documentaire ; reçu final joint, ils recouvrent la suite et ne s'additionnent pas comme nouveaux tests.

Reproduction historique : 14 métriques à 2,78e−16, pilote six fenêtres SGA NEAURC 0,103001 contre ED dense 0,857959 ; H1 corrigé task/conventionnel 0,771116/0,882658 en interne, 0,344924/0,268443 Weather. Ces comparaisons anciennes restent des preuves historiques, pas de nouvelles confirmations. Quatre fixtures auteur SGA et préservation de ses entropies authentiques.

Reproduction compacte nouvelle : **456 vérifications**, refit numérique des 16 modèles, tous les scores, métriques par dataset et huit IC recalculés par une implémentation littérale indépendante ; écart maximal 1,06e−16. Les futures scellées et les forecasts reconstruisent exactement les pertes. Ce refit n'est pas une réévaluation d'hyperparamètres sur test. Les pools bruts restent localement disponibles pour la reproduction trajet→feature ; la distribution réelle future n'est évidemment pas reproductible par simple resampling.

Le ZIP global contient code/snapshots/protocoles, données compactes, modèles de calibration, figures, rapports, handout officiel et reçus, sans datasets ni checkpoints ni gros pools de trajectoires. Le handout officiel conserve les références scientifiques actives et les assets globaux précédents ; les archives de documents restent exclues. Les 99 772 fichiers historiques ont une vérification finale taille/mtime ns, pas une revendication de rehash intégral de leurs quatre Go. Les sources initiales et nouvelles livrées sont hashées ; la vérification finale et le handoff Git précisent les limites et les chemins.

## 11. Verdicts et arrêt

- **Observed** : FPA seule et FPA2 améliorent SGA brut/calibré sur ce panel, contraste secondaire préfixé ; échec en électricité, IC proches de zéro et absence de contrôle de multiplicité simultané.
- **Observed / indéterminé** : le candidat combiné ne franchit pas le critère primaire contre le passif choisi. Un gain de 7,91 % est observé mais son IC inclut zéro ; ce n'est ni une preuve de gain ni une preuve d'équivalence.
- **Non établi** : avantage attribuable aux interventions au-delà des chemins supplémentaires, de la calibration et de la capacité ; les contrôles appariés sont proches. Pas de revendication d'efficacité.
- **Suggested / hypothesis** : une spécialisation de calibration et de contexte pourrait mieux exploiter les contrastes conditionnels ; la faible part entre groupes et le décalage modèle/réel sont des limites du protocole actuel. Aucun potentiel universellement réfuté par ce benchmark.

**Une seule recommandation suivante, non lancée :** 90 min maximum d'analyse offline sur les seuls 80 train/32 validation historiques, zéro nouvelle inférence, pour une correction résiduelle à deux features (r_q, B) au-dessus d'un passif compact, avec crossfit par source et capacité passive appariée. Falsificateur de cette spécialisation : gain AURC de validation <5 % ou direction défavorable dans la majorité des plis source préfixés. Le test actuel reste fermé à toute sélection ; cette étude ne serait pas une confirmation prospective. **Nouvelle autorisation explicite du chercheur requise avant lancement.** Fin de la campagne à la livraison, sans relance automatique.
