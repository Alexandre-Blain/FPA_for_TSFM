# Audit de réplication SGA : pourquoi Traffic contredit-il le papier ?

8 décembre 2026. Mission limitée à deux heures, début10:34:09UTC,
limite12:34:09UTC, réserve de livraison dès12:14:09UTC. La pause de quota est
comprise dans cette limite. [Note superviseur](FPA_SGA_PAPER_AUDIT_BRIEF_20261208.md).

## Réponse scientifique

**Non : avant cet audit, nous n'avions pas vérifié la reproduction des chiffres
publiés.** Le test antérieur validait quatre graphes synthétiques, avec une
partie du calcul réécrite et notre propre DTW. Il ne validait pas le benchmark
de bout en bout. L'ancien rapport parlait d'une adaptation ; sa comparaison
FPA/SGA doit être lue dans ce cadre.

**Observed : le décalage Traffic est réel et demeure inexpliqué au niveau de
la publication.** Après contrôle indépendant du code, nouvelle génération au
dernier H24 et élargissement à toutes les séries locales valides, notre
réplication approchée reste moins bonne que le hasard. Dire que les16 séries
avaient simplement été mal choisies serait désormais insuffisant. Il n'y a
pas de défaut de signe, de graphe ou de masque confirmé par cet audit.

| Expérience | Séries | Prévision/cible | NEAURC, plus petit préférable |
|---|---:|---|---:|
| Publication, Chronos-T5-Mini / Traffic | cohorte auteur | protocole publié | **0,706 ±0,045** |
| Ancienne expérience locale |16|H32, moyenne60, moyenne3 graphesK20|**1,960546**|
| Ancien pool tronqué, même origine |16|premiers24 deH32, moyenne60|**1,534339**|
| Nouvelle réplication approchée |861|dernierH24, médiane20, grapheK20|**1,695276**|
| Même nouvelle procédure, intersection ancienne |16|dernierH24, médiane20|**1,854811**|
| Même nouvelle procédure, autres séries |845|dernierH24, médiane20|**1,690472**|

Le hasard normalisé vaut1. La ligne publiée est le tableau6, page21 du
[papier SGA v1](https://arxiv.org/pdf/2609.28582v1#page=21) ; son ± est un
écart-type rapporté, pas notre intervalle de confiance. La ligne tronquée
ne reproduit pas l'origine auteur. Ces lignes comparent des protocoles et
des cibles différents ; ce tableau n'est pas un classement FPA contre SGA.

![Comparaison des protocoles Traffic](../../result/sga_paper_audit_20261208T103409Z/review_assets/sga_audit_traffic_protocol_comparison.png)

## Définition des métriques et unités

Avec les erreurs réelles y_i, nous trions les exemples par incertitude
croissante, calculons R_k = moyenne des k premières erreurs et intégrons
R_k sur k/n, de1/n à1. C'est l'intégration trapézoïdale du code auteur.
NEAURC = (AURC − AURC_oracle)/(AURC_hasard − AURC_oracle).
Le hasard est l'espérance d'un classement aléatoire sur le panel fixé ;
l'oracle trie les mêmes erreurs. La moyenne discrète de R_k constitue
un autre estimateur, présent dans le texte mathématique du papier.

L'ancien nombre Traffic **1,267885 était une AURC**, pas une NEAURC.
Son hasard vaut0,916415 et son oracle0,550509 ; la normalisation donne
1,960546. L'observation « au-dessus du hasard » reste donc correcte.
Pour les861 nouvelles séries, AURC1,191579, hasard0,854194,
oracle0,368941, donc NEAURC1,695276. Comparer directement les AURC
des deux panels serait trompeur, puisque leurs erreurs ont changé.

La MASE est MAE/d24, où d24 est la moyenne des différences absolues à
24h dans le contexte512. Le cas T000181 a contexte et cible entièrement
nuls et d24=0 : MASE indéfinie. Il est l'unique exclusion technique sur862
séries locales ; aucune exclusion fondée sur une mauvaise performance.
Le code auteur conserve l'inférence de ce cas puis filtre les erreurs
non finies. L'exclure avant collecte change aussi l'alignement RNG des lots.

## Ce que les contrôles de code établissent

Deux consultations indépendantes ont séparé la spécification scientifique
de son implémentation. Le code auteur est épinglé au commit
`03d8133912c4e5c813cae084ca5f5358d7e5a206` ; les sources publiques,
URLs et SHA sont conservées dans paper_consult/author_consult_receipt.json.
Nous avons exécuté ses vraies classes GraphConstructor, SGA, Estimator et
ses utilitaires d'entropie par extractionAST, au lieu de réécrire seulement
une formule supposée équivalente.

- 586 vérifications synthétiques, dont480DTW par énumération indépendante
de tous les chemins de déformation pour longueurs1à4, plus graphes/entropies.
- 192 graphes authentiques sur64 sources : écart maximal de score sauvegardé
5,684e−14. Dix comparaisons auteur/local de métriques concordent.
- 320 objets finalisés,85 760 chemins vérifiés avec marqueurs/hashes.
- Rejeu enseignant sans nouveau tirage de64×60 cheminsH32 :122 880 couples
chemin×position ; aucun PAD/EOS dans le top50, aucun changement de support
par masque numérique, entropies et scores SGA identiques exactement.
- Quatre tests existants de cache/rejeu/préfixe complet passent ;578 tests
offline passent en143,76s, avec un avertissement de publication atomique
Windows.13 tests du handout passent ensuite en5,07s, en recouvrement.

**Observed : aucun bug de calcul SGA confirmé.** Le contrôle porte sur ces
entrées et ce modèle ; il ne prouve pas l'égalité de toute loi de génération
possible ni l'exactitude universelle de chaque chemin logiciel. Aucune
inversion post hoc du score n'est autorisée : elle améliorerait artificiellement
l'ancien panel mais contredirait l'orientation auteur, qui garde les faibles
scores comme faibles risques. Il n'y avait pas d'ex aequo sur les scores SGA
des anciens panels ; la convention des ties n'explique donc pas leur écart.

## Protocole auteur et différences matérielles

La [configuration Traffic auteur](https://github.com/zhangsq-nju/SGA/blob/03d8133912c4e5c813cae084ca5f5358d7e5a206/config/inference/traffic.yaml)
fixe C512, H24, K20 et toutes les séries. H48 était AustralianElectricity,
pas Traffic. Notre ancienne expérience utilisait16 nouvelles sources,
H32, moyenne60 comme prévision commune et moyenne3 graphesK20.
L'origine ancienne17512 correspond au30 décembre2016à16h ; la nouvelle
origine17520 au31 décembreà0h. Le contexte se déplace donc de8h.
La variante renforcée35 graphes ne recrée pas le protocole uniqueK20.

Le [wrapper Chronos auteur](https://github.com/zhangsq-nju/SGA/blob/03d8133912c4e5c813cae084ca5f5358d7e5a206/src/stat_calculators/generate_chronos_t5.py)
utilise la médiane20 pour la prévision ponctuelle ; le texte décrit une
moyenne20. Nous rapportons les deux sans sélectionner la meilleure : sur861,
moyenne20 donne NEAURC1,697231, pratiquement la même conclusion.
La discrétisation de l'intégrale donne1,698023 pour médiane20, sans résoudre
l'écart. Les différences de poids des graphes entre texte et code sont
documentées : code1+entropie/racine1, texte entropie/racine0 ; le seuilDTW
du code est aussi normalisé par longueur de tranche, non explicite dans
l'équation imprimée. Notre port suit le code, sans variante choisie sur résultat.

La nouvelle collecte utilise les poids Chronos-T5-Mini déjà disponibles,
révision `bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, parquet local figé
`eeecad0b82a8c237e212ce6f8d1abecb513e2cec`, même politique déclaréeT1,
topk50/topp1 et entropie top20 renormalisée. Elle appelle la génération HF
native et conserve tokens/valeurs/probabilités, pas seulement un score final.
Les quatre pilotes vérifient l'égalité native/strict-min-H ; les861 contrôles
de support autorisent le partage du pool pour score et prévision. Les doubles
générations identiques des pilotes comptent comme calcul redondant, jamais
comme nouveaux tirages indépendants.

**Ce n'est toujours pas une reproduction exacte de la publication.**
Le code auteur emploie lots64 et seed455555+début_de_lot ; nous avons lots1
et seed455555 par source. Les versions actuelles torch2.11.0,
transformers5.12.1/numpy2.4.4 diffèrent des dépendances auteur ; le calcul
principal est CPUFP32 au lieu de BF16/GPU auteur. Les révisions exactes des
poids/données ayant produit le tableau publié et ses sorties brutes ne sont
pas établies. La source publique peut aussi différer du pipeline exact de
production du tableau. Aucune accusation d'erreur du papier n'est justifiée.

Le pilote BF16 et les essais threads1/2 sont préservés. Le passage FP32 a été
décidé pour le débit avant ouverture des nouvelles erreurs et ne sélectionne
pas une précision selon sa performance. La comparaison numérique des quatre
pilotes, sans cibles, est exportée. Le contrôle BF16 supplémentaire est finalisé sur les16 anciennes séries,
avec mêmes contextes, seed, forme de lot et code que FP32 : NEAURC **1,882997**
en BF16 contre **1,854811** en FP32. Sur les pertes FP32 communes, le score
BF16 donne1,886011. Corrélation de rang0,99118 ;2,982% de tokens différents.
**Observed : la précision seule ne rétablit pas le signe sur ces16 cas.**
Ce diagnostic après résultat ne réfute pas tout effet de précision sur la
population861 ni les effets des bibliothèques et du GPU. Pilote+collecte
BF16 coûtent123,162s de processus modèle, dans le plafond240s annoncé.
Les16 cas et toutes les16 comparaisons fixées sont conservés sans sélection.

L'implémentation publique épinglée date du18 octobre2026, après la v1 du
23 septembre ; les deux commits publics ne fournissent pas le snapshot
expérimental antérieur. Cela limite l'identification du pipeline ayant produit
le tableau, sans démontrer une erreur des auteurs. Voir l'
[historique public](https://github.com/zhangsq-nju/SGA/commit/03d8133912c4e5c813cae084ca5f5358d7e5a206).
Le contrôle de fréquence a aussi vérifié l'injection de metadata avant MASE :
aucun défaut de retard journalier1 à la place du retard horaire24 confirmé.

Une reproduction statistique indépendante, sans import du module d'audit,
recalcule12lignes/60cellules natives par cumul des risques : erreur maximale
9,992e−15. Les identités861/16/845 et l'unique exclusion sont aussi vérifiées.
Les reçus sont dans paper_consult/native_metrics_independent_reproduction.json.
Une erreur de métadonnée introduite dans le nouveau script d'évaluation
mettait l'objet résumé à la place du chemin collection_directory : source
corrigée et amendement séparé, reçu original finalisé préservé. Aucun score,
perte ou conclusion numérique n'est modifié.

## Diagnostics historiques : causes testées et limites statistiques

Les190 cellules de variantes sont toutes exportées, sans sélection après
évaluation. Sur le même ancien poolH32, remplacer moyenne60 par médiane20
et utiliser chaque blocK20 donne NEAURC2,0404/1,8323/1,8872. Avec moyenne20 :
2,0737/1,8110/1,8865. Le grapheK60 unique donne2,0555 ; la moyenne35 graphes
1,9527. Changer simplement l'agrégation des prévisions ou le nombre de graphes
ne résout pas la contre-performance observée. Le H24 tronqué améliore à1,5343,
mais ne devient pas meilleur que le hasard.

Les phases Traffic anciennes donnent SGA NEAURC0,2903 sur21train,
0,4181 sur10validation et1,9605 sur16test. **Suggested : le classement est
sensible au panel et au contexte temporel.** Cela réfute une inversion
globale évidente de l'implémentation ; cela n'explique pas le nouveau résultat
861. Les contrôles FPA et passifs échouaient aussi sur l'ancien Traffic :
FPA r_q et naturalMC1,5481, SD1,3175. La faiblesse du signal entre dispersion
prédictive et erreur réelle est une hypothèse structurelle, pas une preuve
que toute SGA doit échouer sur Traffic.

Le retrait de chacune des16 sources donne NEAURC1,7023à2,0551 : l'effet
n'est pas porté par une seule ligne. Sur ce panel fixe,49 999 permutations
de rangs donnent p_unilatéral_pire=0,00918. C'est un diagnostic conditionnel
supposant l'échangeabilité des rangs entre canaux, non une preuve confirmatoire
robuste à leurs dépendances physiques. Le bootstrap de4999 sources répond
à une autre question : IC95 de l'écart AURC−hasard[−0,06337;+0,56991],
IC95NE[0,6086;2,2990]. Ces deux contrôles ne se contredisent pas : l'un fixe
les16 exemples et randomise leur ordre ; l'autre change les exemples.

Sur861, le même bootstrap donne IC95NE[1,5154;1,8537] et écartAURC
[+0,23972;+0,42977]. Sur l'intersection16 : NE[0,9745;2,2199]. Ces intervalles
conditionnent sur un seul dataset/origine/pool et ne corrigent pas les
canaux corrélés, la sélection historique ou les multiples diagnostics.
Le ±0,045 du tableau auteur provient d'un autre bootstrap et n'est pas un
IC95 comparable. Nous ne transformons pas leur simple non-recouvrement
en test de désaccord entre études.

![Scores et risques réels](../../result/sga_paper_audit_20261208T103409Z/review_assets/sga_audit_score_vs_real_risk.png)

## Diagnostic des deux différences entre équations et code

Après les résultats natifs, une grille factorielle2×2 a été figée, puis
évaluée sans nouvelle génération sur les861 pools sauvegardés. Elle croise
uniquement poids code1+H/racine1 versus H/racine0 et seuil normalisé par
longueur versus seuil sans cette division. Tout le reste demeure le code
public : ce n'est pas une reconstruction complète du pipeline de publication.

| Poids et seuil | NEAURC861 | NEAURC intersection16 |
|---|---:|---:|
| Code/code, référence |1,695276|1,854811|
| Code / seuil sans division |1,842971|1,994526|
| H,racine0 / seuil code |1,762470|1,886011|
| H,racine0 / seuil sans division |1,852275|1,993781|

Les861 scores de référence sont reproduits exactement avant comparaison.
Toutes les cellules sont publiées, aucune retenue pour atteindre le chiffre
du papier. **Observed : ces deux changements isolés ne rétablissent pas le
signe sur ces données.** La grille dure12,587s de processus offline, aucun
modèle chargé. Protocole, scripts, hashes et checkpoints :
code_consult/paper_definition_sensitivity/. Elle ne réfute pas d'autres
différences entre le code public et la chaîne expérimentale de publication.

## Impact sur les conclusions FPA

**Observed :** les chiffres comparatifs antérieurs restent reproductibles
sur leurs données, et cet audit n'a pas modifié leurs sorties historiques.
Le gain secondaire8,25% FPA contre notre SGA adaptée reste un résultat
du protocoleH32/N60 sur64 nouvelles sources, avec ses contrôles et limites.
**Refuted :** ce gain suffirait à montrer que FPA dépasse la SGA au niveau
de performance du papier. Cette inférence n'avait pas de benchmark reproduit.
Il est interdit de comparer FPAH32 à la nouvelle SGAH24 comme si elles
classaient les mêmes erreurs. Le bénéfice incrémental primaire au-delà des
contrôles passifs et l'attribution aux interventions restent non établis.

**Hypotheses ouvertes :** RNG/lots, précision, versions, révisions et chaîne
de production du tableau peuvent contribuer au décalage. Aucun de ces
facteurs ne doit être déclaré cause sans comparaison contrôlée. Le petit
panel16, la moyenne versus médiane, l'intégration, le masque, les deux différences équations/code et le seul passage BF16 testé n'offrent
pas à eux seuls l'explication attendue sous les conditions testées.

## Preuves, conservation et arrêt

Racine : `result/sga_paper_audit_20261208T103409Z/`. Lire REPRODUCE.md,
mission.json, scientific_summary.json, paper_consult/, code_consult/,
diagnostics/, native_bridge_inputs/, native_bridge/, native_bridge_fp32/,
native_bridge_evaluation/, review_assets/, full_suite.xml, handout_tests.xml,
time_ledger.json, preservation_exit.json et complete.json.
Les processus modèle supervisés totalisent1092,948s, soit18,22min, dont
721,820s pour la collecte861 et133,380s de rejeu sans nouveau tirage.
Les générations représentent17900 chemins calculés, incluant les doublons
identiques de pilotes et tests de threads ; le pool principal contient861×20
=17220 trajectoires. Ce sont des comptes de calcul, pas17900 tirages
indépendants. Les coûts offline, consultations et développement se recouvrent
partiellement dans le temps mural et ne s'additionnent pas comme durée totale.
La durée murale finale exacte et les octets sont dans complete.json.

Les processus contrôlés incluent les échecs techniques conservés : premier
scoring refusé pendant le rejeu modèle, puis relancé après arrêt ; tentative
fullBF16 antérieure jamais exécutée car le quota Codex empêchait l'auto-review.
Le temps de quota n'a pas élargi les deux heures de cette mission.

Les861 séries évaluées et T000181 sont inscrites dans le cohort.json
standard de cette racine, avec dataset_id et series_id, pour que les futurs
sélecteurs ne les considèrent pas comme des IDs frais. Les entrées figées
avant génération sont préservées séparément. Pas de dépendance installée,
poids/dataset téléchargé, cloud, entraînement ou opération Git d'écriture.
Les sources publiques auteur seules ont été récupérées avec URLs/hashes.

Branchemain ; HEAD avant commit chercheur
`23759535e477a993ea1773ad7d0142bd85e17fe7`. Le nouveau SHA est inconnu
avant son commit. [État Git exact et propositions sélectives](../../result/sga_paper_audit_20261208T103409Z/GIT_HANDOFF.md).
Conserver result/, données, poids, checkpoints et ZIP non suivis.
[Handout global actualisé](../chatgpt-handout.zip).

**Une seule recommandation suivante, non lancée :**60min maximum pour
un diagnostic contrôlé de l'effet lots/graines sur les128 premières séries
valides dans l'ordre auteur, deux lots64, en gardant notre FP32 et notre
environnement. Scores lots1 déjà disponibles, cibles et pertes médiane20
fixées avant collecte ; publier aussi les nouvelles prévisions sans sélectionner
une variante. Plafond30min de modèle local, aucun téléchargement. Mesurer
d'abord la faisabilité mémoire/débit du premier lot ; ne pas présumer un gain
de batching et arrêter si la projection dépasse le budget. Falsificateur de
l'hypothèse « lots/graines seuls rétablissent le signe sur ces128cas » :
NEAURC lots64 encore≥1 sur les pertes communes. Ce test ne reproduirait pas
à lui seul le tableau861 ni les versions originales. Nouvelle autorisation
explicite requise. STOP à la livraison présente.
