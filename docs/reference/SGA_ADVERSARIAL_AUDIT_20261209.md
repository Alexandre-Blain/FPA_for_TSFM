# Audit contradictoire de la reproduction SGA / Traffic

9 décembre 2026. Audit demandé par le chercheur avant toute critique publique.
Périmètre : vérifier d'abord nos propres erreurs possibles, hors modèle ; aucune
nouvelle inférence, installation ou acquisition de données. La campagne
Traffic/FRED reste suspendue. Les variantes ci-dessous sont des diagnostics
après résultat, pas de nouveaux paramètres de référence.

## Conclusion et niveau de preuve

**Observed : le résultat Traffic / Chronos-T5-Mini du tableau 6 n'est pas
reproduit par le dépôt public épinglé, dans notre environnement Windows/CPU.**
Le CLI auteur donne **NEAURC 1,640621**, contre **0,706 ± 0,045** publié.
Le dépôt et les calculs indépendants concordent sur les mêmes trajectoires.
L'écart est de +0,934621 sur l'échelle normalisée ; le hasard vaut 1 et
l'oracle 0. Une NEAURC supérieure à 1 est valide. Le tableau exprime ces
valeurs en pourcentage : 70,60 publié, 164,06 observé.
[Référence publiée, tableau 6](https://arxiv.org/html/2609.28582v1#A2.SS4).
Le65,60 évoqué précédemment correspond à Tiny au tableau5 ; la figure6 est
un classement agrégé, pas la NEAURC Traffic/Mini.

**Suggested : une erreur de notre port SGA, de notre calcul de MASE ou de
notre normalisation n'explique pas cet écart dans les conditions vérifiées.**
Les contrôles ont une portée finie ; ils ne constituent pas une preuve
universelle d'absence de bug.

**Non établi :** identité avec l'environnement et les sorties qui ont produit
le tableau, variance entre générations sur Traffic complet, cause précise de
l'écart, généralisation aux 27 datasets et 11 modèles, intention des auteurs.
Une non-reproduction documentée ne démontre ni fabrication ni mensonge.

Formulation scientifique défendable : « Avec le dépôt public au commit
03d8133, ses configurations Traffic/Mini et les versions cœur prescrites,
nous obtenons 1,6406 sur Windows/CPU, contre 0,706 publié. Des vérifications
indépendantes des données actuelles, de la génération et du scoring ne
résolvent pas cet écart. Le protocole expérimental original reste à identifier. »

## Ce qui a réellement été exécuté

| Étape | Nature de la preuve | Résultat et limite |
|---|---|---|
| Ancienne comparaison FPA/SGA | H32, prévision moyenne60, sous-panels historiques | Adaptation, pas réplication du tableau ; conclusions comparatives limitées à ce protocole |
| Audit du 8 décembre | Nouvelle collecte H24, 861 séries, lots1/FP32, bibliothèques FPA | NE 1,695276 ; environnement approché, distinct du contrôle actuel |
| Campagne préparée auteur | 862 séries, deux passes20, lots64/BF16, environnement séparé | Primaire455555 complète : NE 1,6406210394802192 ; autres graines incomplètes |
| Premier contrôle `run.py` | Relecture des prévisions en cache ; recalcul auteur graphes/métriques | NE 1,640621 ; ce contrôle n'était pas une nouvelle génération |
| Contrôle natif neuf | Répertoire initial vide, génération once puis multiple forcée, hooks externes | 27 lots finalisés avant arrêt au budget ; dernier lot terminé par continuation autorisée |
| Audit actuel | Empreintes, recomputations indépendantes et sensibilités sur captures finalisées | Accord numérique ; aucune nouvelle trajectoire |

La génération neuve a commencé le 9 décembre à 00:29:23 UTC. Le premier
processus a consommé 13 497,219 s et s'est arrêté sur son budget modèle.
Il restait le lot multiple832 : 30 séries, 600 trajectoires. Aucun token
retourné de cet appel interrompu n'avait été sauvegardé.

La continuation explicitement demandée a relu les forecasts once et rejoué
les réponses des 13 lots multiple **du nouveau run natif**, puis appelé la
fonction native pour le dernier lot. Elle n'a pas remplacé ces réponses par
notre baseline. Elle a consommé 266,734 s de processus modèle, code natif0,
pic mémoire5 381 550 080 octets ; audit croisé final8,688 s. Fin complète à
10:34:31,800 UTC, soit11:34:31 Luxembourg. Les 27 checkpoints antérieurs
restent inchangés. Tous les états RNG Torch/NumPy/Python et paramètres du
dernier appel correspondent à son début interrompu.

Le corpus contient862 séries,28 lots,34 480 chemins calculés et827 520
coordonnées prédites. Les passes once et multiple réinitialisent la même
graine par lot et leurs tokens sont ici identiques : ces deux ensembles ne
sont donc pas des répétitions indépendantes. Une série, `T000181`, a un
dénominateur MASE nul ; elle est générée puis exclue du scoring auteur.
Il reste861 erreurs finies, sans exclusion sur la performance.

Racines : `result/sga_native_fresh_20261209T001919Z/` et
`result/sga_native_finish_20261209T102500Z/`. Lire `state.json`, `complete.json`,
`native_outputs_complete.json`, `completed_before_resume.json`, les captures
et `cross_evaluation/result.json` dans la seconde racine. Le budget_stop de
la première tentative est préservé comme provenance ; son marqueur de
continuation pointe vers l'état complet.

## Audit des sources, données et environnement

Le checkout auteur est propre, HEAD
`03d8133912c4e5c813cae084ca5f5358d7e5a206` ; ses67 fichiers figés sont
conformes aux empreintes. Six scripts de capture initiaux et quatre de
continuation sont également conformes. Les fichiers Chronos installés et
les fichiers Transformers pertinents correspondent à leurs RECORD de
distribution. Les poids, leur configuration et le tokenizer sont vérifiés.

Le chargement auteur actuel et notre archive historique Traffic utilisent
le même Parquet de52 748 547 octets, SHA256
`c2ef1656931b3a33925817c461ccb724dfd19e948ca4c237ead59fc5e6be768f`.
Les862 identifiants, ordre, séries complètes, horodatages, dernières fenêtres,
contextes/cibles float32 et échelles saisonnières concordent. Les différences
float64 avant conversion sont au plus2,98e-8 dans les contextes et1,47e-8
dans les cibles ; les entrées modèle effectives sont identiques.

| Élément fixé | Valeur |
|---|---|
| Données | `autogluon/chronos_datasets`, révision `eeecad0b82a8c237e212ce6f8d1abecb513e2cec` |
| Poids Mini | `bd6a4fde8403b8469acd0abd52852b29dbe61c7b` |
| Entrées | Traffic horaire ; contexte512 ; dernier horizon24 ; toutes les862 séries |
| Génération | Deux passes20 ; lots64 ; graine455555 + début de lot ; température1 ; top-k50 |
| Graphe | Tranches4 ; coefficient0,25 ; normalisation saisonnière ; alpha0,1 |
| Environnement | Python3.12.12 ; Torch2.9.1+cpu ; Chronos2.2.2 ; Transformers4.57.6 ; NumPy2.1.3 |
| Matériel observé | Windows, CPU BF16 choisi par le mode `auto` auteur ;4threads, interop1 |

**Correction de la formulation antérieure « leur environnement sans rien
toucher » :** les sources auteur sont inchangées, mais notre environnement
n'est pas leur machine expérimentale. Le dépôt recommande NVIDIA et annonce
quatre RTX5090 pour les expériences. Nous avons installé les18 dépendances
nécessaires à Chronos/SGA, sans les dépendances des autres familles de modèles.
Les captures remplacent temporairement des méthodes par des wrappers qui
appellent les originaux ; le verrou `fcntl` est adapté à Windows et la
continuation utilise un adaptateur externe de replay.
[README auteur](https://github.com/zhangsq-nju/SGA/blob/03d8133912c4e5c813cae084ca5f5358d7e5a206/README.md).

La v1 du papier date du23 septembre2026 ; le commit actuel date du18 octobre.
Ni les révisions originales données/poids, ni l'environnement complet, ni les
sorties intermédiaires de production du tableau ne sont établis. Les chargeurs
publics ne fixent pas ces révisions. L'identité des deux Traffic actuels ne
prouve donc pas l'identité avec celui de la publication.

L'avertissement ABI NumPy n'est pas dissimulé : l'extension optionnelle
`dtw_cc_numpy` ne charge pas, mais `dtw_cc` charge et l'appel auteur
`dtw.distance(..., use_c=True)` emploie bien ce backend C. Sur cinq exemples
explicites et cinq paires de slices réelles, C, Python et programmation
dynamique indépendante concordent exactement. Cela corrige les anciens
résumés parlant simplement de « DTW Python » ; ce contrôle n'est pas une
certification générale de toute la compatibilité ABI.

## Calculs croisés et contrôles non tautologiques

L'audit de provenance relit les objets finalisés, vérifie leurs hashes et
compare directement les28 lots fresh/finish/baseline. Tous les tokens et
toutes les trajectoires numériques sont bit-identiques ; les probabilités
top20 multiple le sont aussi. Les JSONL natifs correspondent aux captures.
Le premier observateur lit la baseline après retour de la génération et
finalisation des captures ; elle ne fournit pas les nouveaux tirages.

| Quantité, sur les mêmes nouvelles trajectoires | Écart maximal auteur / indépendant |
|---|---:|
| Entropies top20 | 2,67e-15 |
| Score SGA par série | 5,69e-14 |
| Prévision médiane20 | 0 |
| MASE float64 indépendante / GluonTS | 4,42e-7 |
| NEAURC à pertes natives identiques | environ2e-15 |

La valeur CLI est arrondie à six décimales. Sa différence de3,95e-8 avec le
score non arrondi n'est pas un effet de génération. Recalcul littéral de
l'intégrale, sans helper métrique auteur/FPA : **1,6406210394802183**.
Avec les MASE calculées indépendamment : **1,6406210375828336**.
Les861 incertitudes sont distinctes : les conventions d'ex aequo n'expliquent
pas le résultat. Des permutations exhaustives sur un petit exemple vérifient
indépendamment hasard1 et oracle0.

Les wrappers de capture conservent arguments, identité des objets retournés
et RNG sur les tests factices. Ces tests sont distincts d'un essai complet
avec/sans hooks sur le vrai modèle : ce dernier n'a pas été effectué ici.
Full logits, probabilités non tronquées et activations ne sont pas conservés.

Contrôle renforcé : un second reconstructeur sans helper auteur/FPA refait
les862 graphes depuis les captures avec un DTW4×4 littéral et les premières
fusions dans l'ordre d'insertion. Identifiants, couches, représentants,
effectifs, toutes les arêtes et leurs chain_id concordent exactement ; les
listes d'entropies concordent à2,67e-15. Un calcul matriciel par série de Neumann sur le DAG retrouve
les scores à1,14e-13, indépendamment de la récursion auteur. Deux tests avec
baseline volontairement fausse confirment que l'observateur rend les nouveaux
tokens de la fonction originale et signale les différences, au lieu de
renvoyer la baseline. Ces tests utilisent des modèles factices, sans inférence.

## Divergences texte / dépôt et effet mesuré

Le texte décrit notamment moyenne bootstrap, moyenne des trajectoires,
poids par entropie et intégration discrète. Le code courant emploie un score
ponctuel avec std bootstrap tronquée, médiane20, poids1+entropie et intégration
trapézoïdale. Il divise aussi la distance DTW par longueur de tranche.
[Méthode et annexe B.1 du papier](https://arxiv.org/html/2609.28582v1#A2.SS1).

Les sensibilités suivantes ont été calculées après résultat, sur les mêmes
captures finalisées et sans réglage pour rejoindre la publication :

| Diagnostic hors modèle | NEAURC |
|---|---:|
| Référence du dépôt | **1,640621** |
| Moyenne20 pour forecast au lieu de médiane20 | 1,645111 |
| Moyenne de1000 bootstraps auteur, seed0 | 1,634632 |
| Moyenne bootstrap tronquée5–95% | 1,635756 |
| Intégration discrète des risques | 1,645198 |
| Poids entropie sans constante, racine0 | 1,705963 |
| Seuil DTW sans division par longueur | 1,809294 |
| Les deux changements de graphe | 1,821199 |
| Inversion exploratoire du classement SGA | 1,081963 |

**Observed : aucune de ces variantes isolées ou de la combinaison de graphe
fixée ne rétablit0,706.** Ce n'est pas une exploration exhaustive de tous les
protocoles possibles. La convention DTW du texte est incomplète ; les variantes
conservent l'entropie top20 disponible, pas une entropie complète reconstruite.
Les changements de graphe conservent les mêmes pertes et modifient845 graphes
pour le seuil alternatif. Leur référence reproduit scores et nombres de
nœuds/arêtes avant comparaison. Aucun résultat de référence n'est remplacé.

Le bootstrap auteur donne std brute0,088524, std après coupe5–95%0,069463,
intervalle percentile descriptif2,5–97,5%[1,452526 ;1,803481]. Il porte sur les
séries d'un seul pool figé, avec dépendances possibles entre canaux. Ce n'est
ni la variance entre graines ni un test de désaccord avec l'autre étude.
La corrélation Spearman positive0,110667 n'empêche pas une mauvaise AURC : de
grosses pertes apparaissent aux faibles couvertures. Les deux extrémités du
classement contiennent de grosses pertes, d'où l'inversion encore supérieure1.

## Audit des tests et limites des contrôles historiques

Les anciens reçus restent inchangés : audit du8décembre578 tests hors ligne,
586 contrôles synthétiques dont480DTW par énumération,192 graphes authentiques
et122 880 couples chemin×position de replay ; validation AustralianElectricity
32 tests ciblés dont8 de source originale ; préparation/campagne23 tests.
Ces contrôles se recouvrent, ils ne s'additionnent pas comme des tests ou
tirages indépendants. Les anciens panels H32 et les cinq séries Electricity
ne prouvent pas la réplication de Traffic au tableau6.
[Ancien audit](FPA_SGA_PAPER_AUDIT_20261208.md),
[validation Electricity](FPA_SGA_VALIDATION_20261208.md).

Les tests de parité avec le code public ne valident pas, à eux seuls, les
équations du papier. Les tests factices de gate vérifient le flux et les
budgets, pas la qualité de SGA ; certains contrôles natifs sont conditionnés
à la présence de dépendances. Les graphes du premier cross-audit étaient
comparés par score et nombres de nœuds/arêtes, pas par toute leur topologie.
Les tests de décodage de la campagne ne vérifient que forme/valeurs finies ;
le contrôle antérieur des4096 IDs est une preuve distincte. Ces limites sont
conservées dans le dossier d'audit au lieu de présenter tout test passant
comme une validation scientifique complète.

La première relance actuelle de pytest a rencontré des refus d'accès au
répertoire temporaire Windows :482 succès,2 skips,117 erreurs de setup,
aucun échec d'assertion. Elle est conservée. Une relance avec temporaire/cache
neufs dans le workspace et les contrôles complémentaires sont enregistrés
dans le reçu de clôture de cet audit ; aucune dépendance n'a été modifiée.
Cette relance complète passe **595 tests,6 skips,1 warning en131,83s**.
Les six skips viennent de l'absence de `chronos` dans `.venv` ; les tests
natifs correspondants sont couverts par la suite ciblée séparée sans skip.
La suite SGA ciblée dans l'environnement auteur passe40 tests sans skip ;
deux contrôles complémentaires vérifient l'état RNG NumPy complet, Python et
Torch et une intégration manuelle. Les deux tests originaux de capture et les
deux tests de baseline empoisonnée passent également. Les différents reçus
ne doivent pas être additionnés comme des validations indépendantes.

Erreurs et limites réelles de notre historique : ancien nombre Traffic
1,267885 étiqueté AURC/NEAURC de manière ambiguë, comparaison adaptéeH32
distincte du benchmark, contrôle natif initial seulement en cache, affirmation
trop large d'environnement identique, avertissement DTW insuffisamment décrit.
L'ancien audit a déjà corrigé la normalisation ; les scores actuels ci-dessus
sont recalculés indépendamment. Le premier cross-audit de continuation a
échoué dans l'environnement FPA dépourvu de SciPy : le même script figé a été
relancé dans l'environnement SGA, sans nouveau tirage. Aucun de ces incidents
n'a été effacé ni transformé en succès scientifique.

## Dossier reproductible et arrêt

Audit actuel : `result/sga_adversarial_audit_20261209/`. Lire `REPRODUCE.md`,
`complete.json`, `scientific_summary.json`, les logs/JUnit et les trois sous-dossiers :

- `agent_provenance/` : vérification des sources, environnements, poids,
  captures, reprise/RNG et backend DTW ; scripts et reçus avec hashes.
- `agent_metrics/` : intégration littérale, MASE, bootstrap1000, moyenne/médiane,
  inversion, contrôles de tests et résultats par série.
- `agent_paper/` : quatre cellules de graphe, référence puis variantes motivées
  par le texte, avec protocole et sorties par série.

La campagne principale reste à Traffic455555 complète, Traffic455556384
séries appariées plus le lot once384 finalisé ;455557 et FRED non commencés.
Une seule graine complète ne permet pas de publier la moyenne/dispersion des
trois graines prévues. Aucun autre dataset ni modèle n'est autorisé par cet
audit. FPA est exclue des nouveaux calculs.

**Une seule recommandation suivante, non exécutée :** demander aux auteurs,
via le chercheur, les artefacts de reproduction originaux, notamment
commande/configuration effectives, environnement exact, graines, révisions et
sorties par série de la ligne Traffic/Mini. Coût30min de revue hors modèle,
plus attente externe ; zéro calcul modèle. Le brouillon du dossier est local
et aucun message n'est envoyé.
Falsificateur de l'hypothèse d'erreur locale exclue : des sorties auteur à0,706
avec conditions réellement identiques révèlent une première divergence dans
nos données, tirages ou calculs. Toute prise de contact par Codex ou nouvelle
inférence demande une autorisation explicite. STOP à cette livraison.
