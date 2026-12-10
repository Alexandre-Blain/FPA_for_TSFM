# Reproduction SGA Mini — Traffic puis FRED-MD, trois graines

## Autorisation et protocole figé

Le chercheur répond explicitement : « Oui, exécuter Traffic puis FRED avec ces
plafonds ». Cette étape couvre Traffic complet862séries puis FRED-MD107séries,
graines455555/455556/455557, avec réutilisation des deux passes Traffic64
déjà finalisées. Arrêt humain après FRED, même si le seuil passe. Les12autres
datasets restent hors autorisation d'inférence de cette étape. FPA exclue.

Plafonds :24h murales,20h de processus worker (chargement, inférence, graphes
et métriques inclus),2Gio de sorties execution et12Gio de mémoire engagée du
Windows Job. Départ mural fixé à l'approbation enregistrée le8décembre2026
19:40:59UTC ; échéance le9décembre19:40:59UTC. Préparation et pauses sont
comprises dans ce délai. Le superviseur réserve72000s de worker à19:44:42,626UTC.
La durée finale et les pics réels appartiendront aux reçus, pas à ce lancement.

Budget approuvé :
`result/sga_preparation_20261208T170915Z/budget_traffic_fred_APPROVED_20261208T194059Z.json`.
SHA256 : `e4792fcd8c976c172d94c4328567582302d32e7d5562e75ba0ce0a07f135bb44`.
Manifeste versionné : ready_traffic_fred_20261208T194059Z.json dans la même
racine, SHA256 `8df2aabfbb710d342c502e6d90a658cced97ad088e0789899f749de17f2d8869`.
Mission/revue : `result/sga_traffic_fred_20261208T194059Z/`.

Le manifeste initial573e1540… est conservé sans modification, comme les
captures, leur score partiel et les clôtures historiques. Le nouvel overlay
vérifie ces preuves et fige séparément le lanceur/tests actualisés dans
implementation_versions/traffic_fred_20261208T194059Z/. Les chemins du
pipeline auteur, poids, données, versions, graines et paramètres sont inchangés.
Le code initial avant modification est aussi conservé dans before_changes.

Pipeline : Chronos-T5-Mini original, CPU/BF16,4threads, batch64, contexte512,
deux N20, température1/top-k50 ; appels et offsets RNG auteur. Les captures
ne modifient pas les kwargs ni les retours natifs. Tokens et valeurs numériques,
probabilités traitées top20/entropies, graphes, erreurs MASE, scores SGA et
métriques sont conservés. Logits complets, p_sel non tronquée et activations
ne sont pas capturés. Les deux passes sont couplées ; pas40tirages indépendants.

## Arrêts et résultats attendus

Le stage traffic_fred refuse tout passage au troisième dataset. Il respecte
également l'arrêt d'audit si abs(moyenne des3NEAURC FRED−0,380)>0,10. Traffic
reste exempt de ce seuil ; une non-conformité ou un dépassement de ressources
arrête l'étape indépendamment du score. Aucune adaptation de paramètres,
sélection de graine ou substitution de dataset après consultation des scores.

Chaque paire est finalisée atomiquement sous execution/dataset/seed/batch_*.
Un résultat de graine complète est finalisé sous execution/dataset/seed/evaluation,
avec les graphes et métriques natives, bootstrap source1000/graine0, cohortes
et exclusions MASE individuelles. Les résultats provisoires lisent ces
checkpoints finalisés uniquement ; aucune métrique sur fichiers partiels.
current_scores.json indique les graines complètes disponibles. Les résumés
de datasets, puis traffic_fred_complete.json si le gate passe, sont distincts
de complete.json du panel14 qui ne sera pas produit par ce stage.

La livraison doit présenter chaque graine, la moyenne, l'écart-type descriptif
entre trois graines (ddof1) et leur étendue, distincts des bootstrap sources
auteur. Trois graines ne donnent pas une estimation précise de variance.
Comparer aux références Traffic0,706 et FRED0,380 seulement après cohorte
complète et exclusions documentées. Le score Traffic64 déjà observé1,382386
reste partiel et ne constitue pas cette reproduction.

## Vérification réellement exécutée avant lancement

23tests hors ligne réussis,20avertissements,48,07s dans l'environnement
SGA épinglé ; génération factice uniquement. Ils couvrent notamment l'arrêt
après FRED quand le gate PASSE, le gate discordant, la reprise sans nouveau
tirage et byte-identique, les budgets/manifeste versionné, les empreintes et
la frontière de chemins. Les contrôles natifs de fenêtres, décodage, entropies,
graphes/métriques, offsets RNG et captures restent exécutés. XML conservé
dans la revue et copié dans la version figée. Pas de nouvelle suite complète.

Le lanceur publie les scores de graines complètes au fur et à mesure ; aucune
statistique intergraines n'est interprétée avant les trois graines. Le code
de capture scientifique et les fichiers auteur n'ont pas changé. L'import
DTW C optionnel émet l'avertissement ABI NumPy déjà documenté ; le chemin DTW
Python et la génération étaient validés dans les phases précédentes.

## État observé au lancement

À20:10UTC, le chercheur demande la pause des vérifications interactives
pendant que le calcul tourne. La boucle de surveillance Codex est arrêtée ;
le superviseur local et son worker continuent. Dernier état observé :
Traffic primaire128/862séries avec paire complète,5passes finalisées.
Les plafonds et l'arrêt après FRED restent inchangés. Revue des résultats
au retour du chercheur ; aucune notification future automatique promise.

Superviseur actif, deux checkpoints du pilote relus intacts, lot suivant
Traffic/graine455555/start64 commencé. Aucune nouvelle NEAURC complète à cette
date de lancement. L'extrapolation8,42h de génération restante n'est pas une
durée observée ni une borne ; graphes/bootstrap/chargement s'ajoutent.
Les sorties historiques, les données et l'environnement FPA sont préservés.

Git : main, HEAD avant commit chercheur8021b88436cd52c0e8fbeb2ed004adf6ca01ad48.
Aucune opération Git d'écriture. État exact, chemins et raisons, staging
sélectif et message proposés dans GIT_HANDOFF.md de la revue. Les preuves,
poids, données, environnement et handout/ZIP doivent rester ignorés. Le
prochain SHA est inconnu jusqu'au commit du chercheur.

Une seule suite après cette étape : revue scientifique des deux datasets et
de leurs captures avant d'autoriser une extension. Coût proposé pour cette
revue :45min hors modèle,0nouvelle inférence ; falsificateur : protocole ou
calcul non conforme, ou gate FRED dépassé. Cette revue est comprise dans la
livraison des résultats ; les12autres datasets ne partiront pas automatiquement.

## Diagnostic exploratoire de sens du classement, demandé pendant le calcul

Le chercheur observe la mauvaise NEAURC et suggère qu'inverser le score
pourrait améliorer le résultat. Un diagnostic hors modèle réutilise les
scores SGA/pertes sauvegardés, applique la fonction NEAURC auteur à u puis −u,
et conserve le classement stable des égalités. Aucune trajectoire nouvelle,
aucun changement de signe dans la campagne principale, aucune reprise de la
surveillance interactive continue. Le worker local poursuit son protocole gelé.

| Cohorte | NEAURC originale | Classement SGA inversé |
|---|---:|---:|
| Nouvelle collecte native,64séries |1,3823863111|0,8675502014|
| Ancienne collecte FP32/batch1,861séries |1,6952763920|1,0459087448|

**Observed :** inverser améliore ces deux estimations ponctuelles. Sur l'ancien
jeu861, cela ne restaure ni une NEAURC inférieure à1 ni le0,706 publié.
Sur64, T000011 (MASE2,1767) et T000029 (MASE3,3003) ont les rangs1et5
croissants SGA, alors que la MASE moyenne vaut0,62655. Sur861, les trois plus
grosses erreurs ont les rangs23,859et860 : des erreurs importantes se trouvent
aux deux extrémités, donc une inversion ne suffit pas à ordonner correctement
les pertes. Corrélations de Spearman SGA/MASE respectives0,16635et0,10377 ;
le constat ne se réduit pas à une anticorrélation globale.

Un bootstrap exploratoire non tronqué1000/graine0 sur les64séries donne
l'intervalle percentile95%[0,54969;1,86624] pour la NEAURC originale, contenant1.
Il est distinct de la sortie bootstrap auteur, qui calcule un écart-type après
troncature des5% extrêmes de chaque côté, et de la variation entre graines.
Ce diagnostic post hoc n'établit pas un test confirmatoire contre le hasard.
Les déciles et signes examinés ne deviennent pas des choix de protocole.

**Suggested :** le mauvais classement de certaines très grosses erreurs pèse
sur l'AURC, particulièrement aux premières couvertures. La cause de l'écart
de publication reste inconnue : les audits aval sur les mêmes trajectoires
retrouvent les calculs auteur, sans démontrer l'identité de toutes les
conditions expérimentales du papier. Les cohortes complètes et trois graines,
puis le gate FRED, restent nécessaires pour distinguer dispersion/cohorte,
comportement propre à Traffic et problème commun de reproduction.

Les routines auteur confirment le sens annoncé : tri croissant de l'incertitude
et entropie négative reconvertie en entropie positive avant pondération.
Aucune inversion de sens évidente n'est introduite par notre adaptateur.
Ce contrôle ne prouve pas l'absence de toute autre différence au protocole publié.

Preuves : result/sga_inversion_diagnostic_20261208T201534Z/result.json,
reproduce_diagnostic.py, diagnostic_reproduced.json et complete.json. Les
deux calculs reproduits concordent à1e−12 ; inputs et captures vérifiés par
empreintes, sources et protocole conservés,0appel modèle. Aucun test de
production ajouté ou suite complète relancée. Résultats historiques intacts.

## Point provisoire sur 640 séries et inversion du classement

Snapshot finalisé le 8 décembre à 22:15:27 UTC (23:15:27 Luxembourg), graine
455555 : les 640 premières séries Traffic ont leurs deux passes finalisées.
639 sont évaluables ; T000181 a une MASE non finie et est exclue par le code
auteur. Ce préfixe a été fixé avant son scoring, selon l'avancement du calcul,
et ne constitue pas le résultat complet des 862 séries ni des trois graines.

**Observed :** NEAURC 1,7199594400413551 ; AURC 1,2015568663358382 ; MASE
moyenne 0,850845647289105. L'écart-type bootstrap auteur vaut
0,07016901662368168 (1000 réplications, graine 0, troncature auteur des extrêmes),
distinct de la dispersion entre graines. Le recalcul indépendant de NEAURC
concorde exactement ; l'écart maximal MASE est 4,419e-7. Scoring hors modèle
en 42,359 s, dont graphes/SGA 4,547 s ; zéro nouvelle trajectoire.

**Observed, diagnostic exploratoire post hoc :** le même calcul auteur sur
le classement inversé donne NEAURC 0,9862487695551421. Cela améliore le score
ponctuel, mais reste proche du repère aléatoire 1 et au-dessus de la référence
publiée 0,706. L'amélioration à 0,867550 sur les 64 premières séries ne se
maintient pas sur ce préfixe plus large. Aucune conclusion confirmatoire de
différence au hasard, aucune modification du protocole principal et aucun gate
de dataset complet ne sont déduits de ce diagnostic.

Preuves : result/sga_traffic_prefix640_20261208T221410Z/ contient la cohorte
figée, score_fixed_prefix.py, evaluation/complete.json, les métriques et scores
par série, ainsi que inversion_diagnostic.json. Les captures finalisées sont
vérifiées par empreintes. Le wrapper PowerShell du scoring retourne 1 avec
des avertissements natifs sur stderr ; les résultats et contrôles scientifiques
sont finalisés, sans preuve séparée du code retour Python de ce scoring.
L'inversion termine avec code 0. Aucun nouveau test de production ni suite
complète exécutée ; la campagne principale poursuit son budget déjà approuvé,
sans reprise de surveillance continue ni lancement d'un troisième dataset.

## 9 décembre — contrôle du point d'entrée original et des données Traffic

Le chercheur demande pourquoi ne pas utiliser directement `run.py` avec
Chronos-T5-Mini et Traffic, et demande de comparer les données. Le lanceur
existant avait été ajouté pour les captures, la reprise et les budgets ; les
appels aux fonctions auteur ne constituaient pas une validation du point
d'entrée complet. Aucun budget de génération supplémentaire n'est déduit de
cette question. La campagne Traffic/FRED déjà autorisée poursuit son budget.

Commande restreinte, exécutée ici en réutilisant explicitement les prévisions
de la graine primaire complète, dans un répertoire neuf et distinct :

```text
python run.py -m exp_name=main result_name=sga need_std=True model_name=amazon/chronos-t5-mini inference=traffic
```

**Observed :** le point d'entrée sans adaptation échoue avant calcul, même
avec `--cfg job`, sur `ModuleNotFoundError: fcntl`. Un module externe limité
au verrou du fichier TSV remplace cette API par `msvcrt.locking` sous Windows.
Le checkout auteur reste inchangé, vérifié par empreintes. Le second contrôle
exécute réellement le fichier `run.py` original, Hydra et `manager`, avec
interdiction explicite de chargement du modèle/dataset et d'accès réseau.
Les JSONL de cache sont reconstruits à partir des 28 checkpoints finalisés
Traffic/455555, dont toutes les empreintes sont vérifiées. Les graphes, SGA,
MASE, appariements, métriques et bootstrap sont recalculés par le point d'entrée.

Résultat natif : code processus **0**, **27,703 s**, NEAURC **1,640621**,
AURC **1,172131**, MASE moyenne **0,860681**, bootstrap auteur **0,069463**.
Le lanceur donne NEAURC 1,6406210394802192 ; l'écart de 3,948e-8 correspond
à l'arrondi TSV à six décimales. AURC et bootstrap concordent également à
l'arrondi près. Il s'agit de Traffic complet pour une seule graine : 862 séries
générées, 861 évaluables, T000181 exclue pour MASE non finie. Le 1,720 du
préfixe 640 séries ci-dessus demeure un résultat partiel historique.

**Observed :** appel réel du chargeur auteur `load_data` par son chemin Hugging
Face habituel. Le cache Arrow manquait initialement ; il a été créé, sans
nouveaux poids ni inférence. La révision distante est restée
`eeecad0b82a8c237e212ce6f8d1abecb513e2cec` pendant le chargement. Les 862 IDs,
leur ordre, toutes les valeurs brutes et tous les horodatages concordent avec
le Parquet épinglé. Le fichier historique
`data/raw/chronos_incremental_20261126/monash_traffic/train.parquet` a la même
empreinte SHA-256, effectivement recalculée :
`c2ef1656931b3a33925817c461ccb724dfd19e948ca4c237ead59fc5e6be768f`.
Contextes C512, cibles H24 et fréquence horaire concordent ; les tableaux
float32 sont identiques sur les 862 séries, les échelles saisonnières aussi.
Les valeurs avant conversion diffèrent au maximum de 2,9755e-8 en contexte
et 1,4639e-8 en cible. La MASE auteur effectue elle-même la conversion float32.

**Refuted pour ces artefacts actuels :** un fichier Traffic différent entre
nos tests locaux et le chargeur actuel du dépôt, ou une différence du calcul
aval expliquant l'écart 1,640621 contre 0,706. **Non établi :** identité avec
la révision de données effectivement utilisée pour le papier, parité de
génération par le point d'entrée complet, reproduction des trois graines ou
cause de l'écart publié. Ce contrôle réutilise les trajectoires ; il ne valide
pas une nouvelle génération native.

Preuves et reproduction : `result/sga_cli_traffic_audit_20261209/`, notamment
`dataset_comparison.json`, `per_series_input_comparison.json`,
`native_cached_entrypoint_result.json`, les logs, TSV et empreintes. Zéro nouvel
appel modèle. La tentative hors ligne initiale échoue faute de cache ; une
première comparaison en mémoire est interrompue uniquement dans son propre
processus, puis remplacée par une comparaison Arrow par lots. Tentatives et
script initial préservés. L'essai final prend 96,656 s hors clôture documentaire ;
ce temps ne comprend pas les tentatives antérieures. Aucun test de production
ajouté ni suite pytest relancée. Le wrapper PowerShell signale 1 à cause des
avertissements stderr ; le code 0 du sous-processus `run.py` est enregistré
directement par `subprocess.run`, distinct de ce wrapper.

Une seule recommandation suivante : une génération neuve Traffic/Mini/455555
via le point d'entrée auteur, après la campagne courante, mêmes paramètres
et quatre threads, sorties séparées et captures transparentes. Coût extrapolé
sur la graine complète observée : environ 3,24 h de génération ; plafonds à
faire valider avant lancement : 4 h murales, 3 h 45 de processus modèle,
12 Gio mémoire, 512 Mio de sorties. Falsificateur de parité : tokens ou
prévisions différents sous les mêmes versions, matériel, graines et politique.
Il faut préparer/figer le contrôle de capture et obtenir ce budget supplémentaire
avant toute nouvelle inférence ; aucun contrôle de génération n'est lancé ici.

## 9 décembre — campagne suspendue, nouvelle génération par le CLI auteur

Cette section supersède le statut « contrôle proposé, non lancé » ci-dessus.
Le chercheur demande explicitement de mettre notre campagne en pause et de
faire une génération neuve par le point d'entrée auteur, puis de comprendre
les écarts éventuels. Il ajoute de passer leurs trajectoires dans nos calculs.
Le contrôle conserve les plafonds proposés : 4 h murales, 3 h 45 de processus
modèle, 12 Gio de mémoire et 512 Mio de sorties. Ce choix ne vaut aucune
autorisation d'élargir à d'autres graines ou datasets ni de reprendre FRED.

**Observed, pause effective :** un marqueur de contrôle explicitement identifié,
placé avant la prochaine passe multiple, utilise la protection existante contre
les états pending pour refuser une nouvelle génération après finalisation de
la passe once en cours. Aucun code scientifique ni checkpoint finalisé n'est
modifié. L'ancienne tentative termine avec code 1/statut failed, attendus pour
cet arrêt de contrôle ; le reçu séparé `pause_complete.json` établit la pause
demandée, et non une défaillance de score. Le marqueur est conservé hors des
données d'exécution. Tous les checkpoints antérieurs restent intacts ; aucun
pending brut n'est laissé. État arrêté : Traffic/455555 complet, 862/862 séries
appariées, 28 passes, NEAURC 1,6406210395 ; Traffic/455556, 384 séries appariées,
13 passes, dont once finalisée pour les 64 séries suivantes (batch384).
455557 et FRED non commencés. Ancien worker : 16 635,078 s cumulées ; pic
mémoire engagée 10 290 556 928 octets. Pas de reprise automatique.

**Observed, nouveau lancement :** racine
`result/sga_native_fresh_20261209T001919Z/`. Départ mural 00:19:19 UTC le
9 décembre ; limite 04:19:19 UTC (05:19:19 Luxembourg). Superviseur démarré
00:29:02,683 UTC ; chargement natif du modèle puis première génération observés
à 00:29:23 UTC. Modèle natif T5ForConditionalGeneration, CPU/bfloat16, 4 threads,
interop 1, graine effective 455555 et RNG CPU encore dans son état initial semé.
Il ne s'agit pas encore d'un score complet ni d'un résultat de reproduction.

Commande réellement lancée par le superviseur de ressources :

```text
python ORIGINAL_SGA/run.py -m exp_name=main result_name=sga need_std=True model_name=amazon/chronos-t5-mini inference=traffic must_inference_once=True must_inference_multiple=True dump_u_dict=True
```

Répertoire de travail neuf sans prévisions en cache ; les deux options must
forcent la génération, et dump_u_dict ne change que les sorties conservées.
Le CLI/Hydra/manager/chargeur et les boucles auteur restent inchangés : toutes
les 14 passes once, puis toutes les 14 passes multiple. Traffic complet, graine
455555, C512/H24/N20×2/batch64/T1/top-k50 ; 34 480 chemins calculés prévus.
Les révisions auteur/modèle/dataset et l'environnement isolé sont conservés.
L'accès réseau est désactivé ; aucun modèle, dataset ou paquet supplémentaire.

Une capture externe observe les entrées/sorties originales de generate et du
tokenizer, sans changer arguments, objets retournés, RNG ou paramètres. Seul
le verrou TSV utilise l'adaptation Windows déjà vérifiée. Le comportement natif
de grad/inference_mode est conservé (contrairement au contexte inference_mode
du lanceur historique), mesuré et non ajusté pour retrouver un score.
Tokens, entrées tokenisées, contextes, échelles, trajectoires numériques,
probabilités traitées top20 de multiple, états RNG, paramètres et durées sont
finalisés atomiquement par lot. Logits complets, probabilités non tronquées
et activations non conservés, déclarés explicitement.

**Contrôles préalables réellement exécutés :** deux cas hors modèle once/multiple
avec génération factice vérifient arguments, identité des sorties, tokens,
probabilités, RNG et chemins numériques inchangés, ainsi que les empreintes des
captures atomiques. Le CLI original avec `--cfg job` et la capture chargée termine
code 0, sans modèle. Le calcul croisé est rejoué sur les anciennes trajectoires :
861 sources évaluables, max erreur SGA 5,684e-14, MASE 4,419e-7, écart NEAURC
à pertes identiques 3,948e-8 (arrondi TSV), contrôle réussi en 6,969 s.
Ce dernier est une validation hors modèle sur des trajectoires existantes,
pas une génération neuve supplémentaire. Pas de suite pytest générale relancée.
Preuves : `result/sga_native_cross_validation_20261209T0030Z/` et fichiers
`test_observer.py`, `preflight/result.json`, `protocol.json` du nouveau contrôle.

À chaque lot neuf, les tokens, chemins et probabilités sont comparés aux captures
de notre graine complète, et le premier écart de token est enregistré. Après
fermeture des JSONL/TSV natifs, un audit automatique hors modèle passe ces
nouvelles trajectoires dans notre port SGA et nos calculs d'entropie, nombres
de nœuds/arêtes, MASE et NEAURC. Les pertes identiques sont aussi utilisées pour
isoler le calcul des métriques ; le traitement des égalités est explicité.
Les erreurs par série et écarts au baseline sont conservés, sans réglage ou
nouveau tirage conditionné aux résultats. Le superviseur s'arrête après cet audit,
ou au plafond ; aucun redémarrage ni élargissement automatique.

**Prochain gate unique :** revue des captures et de l'audit final, 30 min hors
modèle, zéro nouvelle inférence. Falsificateur de parité : tokens ou trajectoires
différents à conditions figées, ou divergence du calcul sur les mêmes trajectoires.
Toute inférence diagnostique supplémentaire et toute reprise de notre campagne
attendront une nouvelle instruction du chercheur. Les résultats restent ouverts.

## Clôture du contrôle natif et audit contradictoire — 9 décembre2026

Le contrôle a d'abord atteint le plafond modèle après13 497,219s :14 lots
once et13 lots multiple finalisés, dernier lot832 interrompu sans tokens
retournés. Sur instruction « finish it », la continuation séparée a conservé
les27 lots, relu once, rejoué les13 réponses multiple du **nouveau run natif**
et généré nativement les30 séries restantes. RNG complet du dernier appel
identique ; code natif0 ;266,734s processus modèle ; pic5 381 550 080octets.
Fin10:34:31,800UTC le9décembre. Première tentative budget_stop préservée,
marqueur de continuation complet ajouté sans réécrire les checkpoints.

**Observed :862 séries générées,861 MASE finies ; NEAURC1,640621**, contre
0,706 publié pour Mini/Traffic au tableau6. Toutes les nouvelles trajectoires,
tokens et probabilités capturées concordent avec la baseline. L'audit croisé
sur ces mêmes trajectoires donne1,64062103758, puis intégration indépendante
à pertes natives1,64062103948. Full logits/activations non conservés.

Racine de clôture : result/sga_native_finish_20261209T102500Z/, state.json,
complete.json, native_outputs_complete.json et cross_evaluation/. Le premier
cross-audit a échoué dans l'environnement FPA dépourvu de SciPy ; le même
script figé a été relancé dans l'environnement SGA,8,688s, sans nouvelle
inférence. L'ancien progress.py suit désormais le marqueur de continuation.

À la demande suivante du chercheur, un audit contradictoire **hors modèle**
vérifie sources/données/environnement, reprise, tests et calculs indépendants :
[rapport complet](SGA_ADVERSARIAL_AUDIT_20261209.md). Les862 graphes ont été
reconstruits intégralement, arêtes exactes ; calcul matriciel SGA max1,14e-13.
Bootstrap, moyenne20, intégration discrète, poids et seuil alternatifs n'expliquent
pas0,706 ; inversion complète1,081963. Variance intergraines Traffic complet
toujours non mesurée. La campagne principale reste suspendue.

Correction de deux formulations antérieures : ce sont les sources auteur
inchangées, avec captures/verrou/reprise externes, sur Windows/CPU BF16,
pas l'environnement matériel exact du papier. L'avertissement ABI concerne
dtw_cc_numpy optionnel ; le DTW effectif du graphe est bien le backend C,
vérifié hors modèle sur10 cas contre Python et DP indépendante.

Le résultat est une non-reproduction locale solide du code public actuel,
sans cause établie ni preuve de mensonge. Une seule suite proposée : demande
des artefacts originaux Traffic/Mini aux auteurs via le chercheur,30min hors
modèle plus attente externe, avec brouillon local ; aucun message envoyé.
Falsificateur : première divergence localisée sous conditions réellement
identiques avec leurs sorties0,706. Contact par Codex ou inférence nouvelle
demande une autorisation explicite. STOP ; les gates antérieurs sont historiques.

## Deux nouveaux tests directs, sans notre capture - 9 decembre2026

Le chercheur autorise Traffic/Mini sur une autre graine, puis FRED-MD/Mini,
sans contrainte de budget, et demande le retour des que le script tourne.
Grille figee avant nouveaux resultats : Traffic862/H24/455556, puis
FRED-MD107/H12/455555. Depart effectif 2026-12-09T11:19:47.917779+00:00 ;
superviseur PID4144, premier CLI natif PID10540.
Observed : processus demarre ; aucun nouveau score complet a ce handoff.

Sources auteur et versions existantes conservees. Dossiers vides, generation
once/multiple et graphes forces. Aucun native_observer/sitecustomize/hook
modele, sauvegarde de forecasts personnelle ni adaptateur de reprise.
Seul verrou TSV fcntl adapte a Windows. Sauvegardes natives uniquement ;
tokens bruts/logits/activations non captures dans ce controle d'isolation.
FRED Arrow natif prepare ; deux chargeurs et configurations passes sans modele.
4tests offline du lanceur/suivi passent ; pas de suite generale relancee.

Racine result/sga_native_pair_20261209T111028Z/, protocol.json, preflight.json,
launch_receipt.json, state.json, REPRODUCE.md ; progression via progress.py.
Pas de plafond mural/modele, pas de relance ou extension automatique.
Jobs successifs pour limiter la memoire ; RAM libre observee environ2,6Go,
fichier d'echange disponible. References publiees Traffic0,706 etFRED0,380.
L'ancienne campagne instrumentee reste suspendue, ses checkpoints intacts.

STOP assistant apres lancement. Gate suivant unique : revue30min hors modele
des deux sorties natives finalisees, zero nouvelle inference. Un ecart
persistant sans nos hooks refute leur necessite pour produire cet ecart.
Toute inference supplementaire attend une instruction. Les etats suivants
sont historiques ; aucun resultat nouveau ni variance intergraines etabli.

La commande PowerShell de lancement unique est run.ps1 dans cette racine.
Les commandes exactes run.py sont dans REPRODUCE.md et dans state.json.
Le suivi standard-library lit uniquement les messages tqdm des logs natifs,
jamais les previsions partiellement ecrites. Total1938series-passes,32lots de
generation et38760chemins calcules prevus ;878880coordonnees. Ces comptes ne
representent pas des tirages independants, les deux passes restant couplees.
Les sorties d'un job ne sont scellees qu'apres fermeture du CLI auteur.
Pas de checkpoint par lot personnalise : une interruption peut perdre la
passe native non terminee ; fichiers partiels conserves, aucune reprise automatique.
Les contraintes de temps precedentes sont levees pour cette paire seulement.
