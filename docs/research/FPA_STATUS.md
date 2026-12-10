<!-- CONTEXT_PANEL_20261210 -->
## Terminé : extension bornée du pilote D0:8, 10 décembre 2026

London T002788 (64/64) réutilisé ; Electricity Hourly T000091 (58/64) et
Traffic T000289 (24/64) arrêtés proprement au plafond de temps. Total :
146 paires extérieures, 2 336 suffixes conditionnels et 58 400 positions.
Les D observés sont positifs ; les RSE descriptives sont 16,85 %, 20,98 % et
42,54 %, sans IC calibré ni inférence de population. Parités réelles, audit
des entrées/seeds et revue indépendante des deux premières unités par contexte
passent. Analyse sans nouveaux appels modèle.

Temps modèle cumulé avec le pilote : 1 793,03/1 800 s ; stockage conservateur
dernier reçu : 27 492 584 octets/64 Mio. **18 tests ciblés hors ligne passent
en 5,83 s ; 13 tests handout passent en 2,89 s.** L'audit Markdown couvre
105 fichiers/647 liens, sans lien cassé. Résultats, décompositions, reçus et
limites dans le [rapport](../reference/FPA_SEQUENTIAL_CONTEXT_PANEL_20261210.md) et
`result/sequential_context_panel_20261210T101322Z/`.
Résultats partiels préservés ; aucun retry, quatrième contexte ou nouveau run
n'est autorisé. STOP pour revue du chercheur.
<!-- CONTEXT_PANEL_END -->

<!-- SEQUENTIAL_REAL_PILOT_20261210 -->
## Terminé : pilote naturel D0:8 — 10 décembre 2026

**Observed** : 64/64 paires, 128 préfixes et 1 024 suffixes conditionnels ;
25 600 nouvelles positions, un contexte London Smart Meters T002788, H32.
D = 0.021696397, SE Monte Carlo descriptive =
0.0036553772. Parité réelle et audits passent dans leur
périmètre ; aucun gain de risque réel ni généralisation déduit d'un contexte.
658 tests pass/6 skip ; 22 ciblés finaux et 13 handout pass, avec recouvrement.
Budget autorisé 4 h depuis 09:09:47 UTC ; consommation et limites au [rapport](../reference/FPA_SEQUENTIAL_REAL_PILOT_20261210.md).
Racine `result/sequential_chronos_pilot_20261210T090947Z/`.
**STOP après livraison.** Aucun élargissement, nouvelle inférence ou reprise SGA.
Les anciens états ci-dessous sont historiques ; seule cette autorisation bornée
a supersédé leur STOP. La prochaine étape exige une décision du chercheur.
<!-- SEQUENTIAL_REAL_PILOT_END -->

<!-- SEQUENTIAL_NIGHT_20261209 -->
## Terminé : validation séquentielle hors modèle, 9–10 décembre 2026

**Observed** : A–D terminés, zéro nouvelle inférence préentraînée,
téléchargement, installation ou opération Git d'écriture. Grille de
585 cellules / 599040 réplications, plus contrôles optionnels et
acquisition temporelle. Identités et reprise passent ; faibles effets souvent
imprécis ; IC normaux non certifiés. Les alertes HT rare restent déclarées.
176 sources historiques de développement, huit familles : gain incrémental
FPA b0 non établi ; signal Haar exploratoire, meilleur passif conservé.
48 pools natifs / 3 024 variantes SGA : ordre sensible, rangs relativement
stables ; chemins non observés nombreux mais faible poids GC. La cause de
l'écart Traffic à la publication reste inconnue.
Suite : 622 pass / 6 skip ; 41 tests ciblés finaux passants, avec recouvrement.
[Rapport](../reference/FPA_SEQUENTIAL_VALIDATION_20261209.md), racine
`result/sequential_validation_night_20261209T223952Z/`. Anciens runs intacts.
STOP. Le pilote réel d'un contexte est seulement proposé, pas autorisé.

Complément exact final : 32 décompositions coordonnée/futur, 18 cellules nulles
et 15 biais ANOVA ; aucun nouveau tirage. Bilan global actualisé et seal sous
`result/sequential_coordinate_addendum_20261210T0219Z/`. Première livraison
scellée intacte ; même plafond, aucune nouvelle autorisation ni inférence.

<!-- SEQUENTIAL_NIGHT_END -->

<!-- SGA_NATIVE_PAIR_20261209 -->
## En cours - deux tests directs du CLI auteur, 9 decembre2026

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


<!-- SGA_ADVERSARIAL_AUDIT_20261209 -->
## État actuel — contrôle natif terminé, audit contradictoire hors modèle

**9 décembre2026 : observed.** Traffic/Mini/455555 complet par CLI auteur :
NEAURC **1,640621**, contre0,706 publié ;862 séries générées,861 MASE finies,
unique exclusion techniqueT000181. Contrôle neuf interrompu au budget puis
terminé sur instruction :27 lots préservés, dernier lot30 séries généré
nativement ; fin10:34:31,800UTC. Captures/JSONL/tokens/trajectoires/probabilités
concordants avec notre baseline sur28lots. Ce n'est pas un run ininterrompu
ni l'environnement exact du papier : Windows/CPU BF16, captures et reprise
externes documentées ; checkout auteur inchangé.

Audit actuel sans nouvelle inférence :67 sources auteur et scripts vérifiés ;
données Traffic actuelles/historiques identiques ;862 graphes entièrement
reconstruits indépendamment, toutes arêtes exactes ; second calcul matriciel
SGA max1,14e-13 ; MASE max4,42e-7 ; NEAURC littérale1,6406210394802183.
Moyenne20, bootstrap, AURC discrète, poids entropie et seuil DTW alternatifs
testés sans rejoindre0,706. Inversion complète1,081963. Variance entre graines
Traffic complet non mesurée ; aucun mensonge ni cause de l'écart établi.

Suite complète relancée hors ligne :595pass/6skips/1warning en131,83s,
après une tentative conservée avec117 erreurs de setup d'accès au Temp Windows.
Suite SGA ciblée dans l'environnement séparé :40pass,0skip ; contrôles factices
complémentaires capture/RNG/baseline fausse passants. Les reçus se recouvrent.
[Rapport contradictoire](../reference/SGA_ADVERSARIAL_AUDIT_20261209.md).
Preuves : result/sga_adversarial_audit_20261209/ et
result/sga_native_finish_20261209T102500Z/. Campagne principale toujours
suspendue :455556384 séries appariées + once384 ;455557/FRED non commencés.
STOP. Une seule suite proposée : dossier neutre aux auteurs,30min hors modèle,
aucun envoi par Codex sans autorisation. Les états suivants sont historiques.

<!-- SGA_TRAFFIC_FRED_20261208 -->
## Priorité actuelle — campagne suspendue, génération native neuve en cours

**9 décembre 2026, décision chercheur :** pause réelle de notre campagne,
génération neuve Traffic/Mini/455555 par `run.py` auteur, puis calcul croisé de
ses nouvelles trajectoires dans nos routines. Pause atteinte après finalisation
de Traffic455556/b384/once, aucune passe interrompue, aucun pending brut ni
checkpoint modifié. Traffic primaire complet ; sensibilité455556 : 384 séries
appariées et 13 passes ; autres graines/FRED non commencés. L'ancien code1
est l'arrêt de contrôle volontaire, documenté par `pause_complete.json`.

**Observed :** superviseur natif démarré à 00:29:02 UTC (01:29 Luxembourg),
premier appel generate natif à 00:29:23 ; pas de nouveau score complet.
Racine `result/sga_native_fresh_20261209T001919Z/`, protocole et sources figés,
répertoire vide et génération forcée, capture externe transparente. Plafonds
4 h murales depuis00:19:19 UTC, 3 h45 processus modèle,12 Gio/512 Mio ; arrêt
au plus tard04:19:19 UTC, puis aucun nouveau tirage. Captures/écarts par lot,
puis audit croisé automatique hors modèle. Deux cas de capture factice et
configuration CLI sans modèle passent ; replay croisé861sources concordant,
maxSGA5,684e-14/MASE4,419e-7. Pas de pytest général relancé. État de lancement,
pas reproduction terminée. [Rapport](../reference/SGA_TRAFFIC_FRED_20261208.md).
Prochain gate : revue30min hors modèle des sorties, sans nouvelle inférence.
Les sections suivantes conservent les états antérieurs comme provenance.

## Contrôle natif et données — 9 décembre 2026

**Observed :** Traffic complet/455555 terminé : 862 séries, 861 MASE finies,
NEAURC 1,6406210395. Le `run.py` auteur est réellement exécuté en mode cache,
avec les prévisions sauvegardées : code 0, 27,703 s, NEAURC 1,640621,
AURC 1,172131, bootstrap auteur 0,069463. Graphes/métriques recalculés ;
zéro nouvelle génération. Adaptation externe du verrou TSV Windows seulement ;
sans adaptation, l'import `fcntl` échoue. Checkout auteur inchangé.
Le chargeur Traffic réel retrouve le même Parquet que nos fichiers historiques
(SHA c2ef1656…), 862 IDs/ordre/valeurs/horodatages conformes, C512/H24/h,
contextes et cibles float32 identiques, échelles saisonnières identiques.
Révision des données du papier non vérifiée ; génération par le point d'entrée
complet non refaite. Preuves : result/sga_cli_traffic_audit_20261209/.
Pas de suite pytest relancée. État ponctuel 00:09:25 UTC : deuxième graine
Traffic 320/862 appariées, campagne toujours en cours ; surveillance continue
non redémarrée. Le contrôle final dure 96,656 s hors tentatives antérieures.
Une seule suite proposée : contrôle de génération natif séparé après cette
campagne, environ 3,24 h extrapolées, budget supplémentaire et capture à figer
avant lancement. [Détails, plafonds et limites](../reference/SGA_TRAFFIC_FRED_20261208.md).

# Traffic et FRED complets — calcul autorisé en cours

**Point provisoire 8 décembre, 22:15 UTC :** Traffic graine 455555,
640 séries appariées, 639 évaluables (T000181 exclue pour MASE non finie).
NEAURC 1,719959 ; AURC 1,201557 ; MASE moyenne 0,850846. Inversion exploratoire
du même classement : NEAURC 0,986249, proche du repère aléatoire 1, au-dessus
du 0,706 publié. Préfixe incomplet, aucune conclusion intergraines ni gate.
Scoring auteur hors modèle et contrôle indépendant concordants ; zéro nouvelle
inférence, aucun changement de protocole. Preuves :
result/sga_traffic_prefix640_20261208T221410Z/. Ce point actualise le snapshot
128 séries ci-dessous ; surveillance continue toujours en pause.

**Diagnostic ponctuel demandé pendant la pause :** sur les captures déjà
sauvées, inverser le classement donne NE1,382386→0,867550 sur64séries et
1,695276→1,045909 sur l'ancien861FP32/batch1. Diagnostic exploratoire,
0appel modèle ; aucune modification du signe dans la campagne principale.
De grosses erreurs sont classées très tôt ; inversion insuffisante pour
retrouver0,706 sur861. Cause de l'écart au papier non établie. Preuves dans
result/sga_inversion_diagnostic_20261208T201534Z/. Surveillance continue
toujours en pause ; worker local inchangé. [Analyse](../reference/SGA_TRAFFIC_FRED_20261208.md).

**Mise à jour :** le chercheur demande une pause des vérifications Codex
pendant l'exécution. Surveillance interactive arrêtée ; superviseur et worker
locaux continuent avec les plafonds et l'arrêt après FRED. Dernier état
observé20:10UTC : Traffic primaire128/862séries avec deux passes finalisées,
cinquième passe finalisée ; aucun nouveau score de dataset complet disponible.
La revue scientifique attend le retour du chercheur. Pas de notification
automatique promise. Cette pause ne modifie pas le budget mural.

Le chercheur a confirmé24h murales/20h worker/2Gio/12Gio, trois graines,
Traffic862 puis FRED107, arrêt après FRED. Départ mural19:40:59UTC le8décembre,
échéance9décembre19:40:59UTC ; superviseur démarré19:44:42,626UTC.
**Observed :** pilote relu intact, prochain lot Traffic primaire commencé.
Pas encore de nouveau score de dataset complet.23tests hors ligne réussis,
dont arrêt après FRED même si gate passant et reprise byte-identique.
Sources auteur/env/données/paramètres inchangés ; lanceur et tests de contrôle
figés sous un nouveau manifeste, gel initial préservé. Aucun Git write.
[Rapport](../reference/SGA_TRAFFIC_FRED_20261208.md).
Mission result/sga_traffic_fred_20261208T194059Z/ ; captures sous
result/sga_preparation_20261208T170915Z/execution/. Pas d'élargissement aux12autres.
Les états d'attente et scores partiels ci-dessous sont historiques.

<!-- SGA_PILOT_SCORING_20261208 -->
# Score du lot Traffic64 — 8 décembre 2026

**Observed :** à la demande du chercheur, les captures natives sont scorées
hors modèle : NEAURC1,3823863111, AURC0,7468223424, MASE moyenne0,6265482851,
bootstrap source std0,2562996322 (1000rééchantillonnages/graine0).64séries,
graine455555, aucune exclusion. Ce sous-ensemble ne reproduit pas encore la
ligne Traffic862du tableau (référence0,706). Aucune mesure intergraines ni
gate moyen évalué. Nouveaux appels modèle :0. Graphes+SGA0,141s ; processus
initial10,313s. NEAURC indépendante maxΔ1,333e−15 ; MASE maxΔ1,806e−7.
Reprise vérifiée code Python0, fichiers finalisés byte-identiques. Cibles
numériques utilisées dans cette nouvelle phase ; captures initiales intactes.
[Rapport et addendum](../reference/SGA_NATIVE_PILOT_20261208.md).
Preuves : result/sga_pilot_scoring_20261208T193534Z/evaluation/complete.json.
Budget Traffic+FRED trois graines24h/20h/2Gio/12Gio demandé, non confirmé.
STOP avant nouvelle inférence. Les phases datées ci-dessous sont historiques.

<!-- SGA_NATIVE_PILOT_20261208 -->
# Pilote natif Traffic64 terminé — 8 décembre 2026

**Observed :** pilote explicitement approuvé (« ok go »), graine455555,
64séries complètes du premier lot, deux passes N20. Processus789,515s,
génération722,875s, pic mémoire engagée9,442Gio, sorties3 659 376octets.
Plafonds20min murales/15min processus/2Gio/12Gio respectés. Deux checkpoints
atomiques intacts ; aucun état partiel. Les2560chemins calculés ont des tokens
identiques entre passes : au plus1280chemins distincts, couplage RNG conservé.
Décodage/médiane natifs vérifiés ;30 720entropies recalculées, maxΔ2,665e−15.
Cibles non décodées, aucune nouvelle métrique/NEAURC ni estimation intergraines.
Code/env/données/poids gelés inchangés ; contrôle final hors modèle réussi.
[Rapport](../reference/SGA_NATIVE_PILOT_20261208.md).

**Suggested :** extrapolation restante Traffic+FRED trois graines8,42h de
génération, hors graphes/bootstrap/chargement. Total14datasets125,24h extrapolées,
dont M4Yearly54,12h ; aucune validation mémoire H30/H48/H56. Une seule suite
proposée : Traffic+FRED trois graines, arrêt explicite après FRED à ajouter
et tester avant inférence ; plafonds24h murales/20h worker/2Gio/12Gio.
Proposition NON approuvée. Gate FRED abs(moyenne−0,380)>0,10 inchangé.
STOP ; [handoff](FPA_HANDOFF.md). Phase préparatoire ci-dessous historique.

# Préparation SGA 14 datasets — 8 décembre 2026

**Observed :** préparation sans inférence, environnement auteur isolé, 14 datasets
complets et 32 624 séries éligibles, graines futures 455555/6/7. Fenêtres,
cibles, échelles et ordre reconstruits exactement ; références Mini vérifiées.
Le panel est prêt pour revue de budget, pas une reproduction modèle terminée.
[Rapport complet](../reference/SGA_PREPARATION_20261208.md).

Sur les ensembles sauvegardés de861séries Traffic, l'environnement auteur épinglé
retrouve NEAURC1,695276 ; entropies/graphes/métriques concordent à l'arrondi.
Le recalcul des échelles/MASE ne résout pas l'écart au 0,706 publié.
Génération native BF16/batch64 et révisions historiques restent à vérifier.
Prévisions nouvelles : zéro. Aucun gain FPA revendiqué ; FPA exclue.

Suite FPA : 593 réussis/4 ignorés, 3 avertissements, 140,97s. Les 4 tests
propres aux dépendances auteur sont couverts dans les 20 tests ciblés de
l'environnement séparé (recouvrement ; pas de total additionné), génération
factice uniquement. XML et tentatives conservés dans
result/sga_preparation_20261208T170915Z/. Capture et reprise par passe,
budget lié au gel, pilote sans cible et arrêt sur moyenne des graines testés.
Un cas final supplémentaire vérifie les copies raw possédées hors du cache,
sans masquer une corruption du cache. La suite complète précède cet ajout.

Extrapolation CPU trois graines : 16,54–104,73h, scénario majoré158,26h,
sans mesure du nouvel environnement. Une seule suite proposée : premier batch
Traffic64/graine455555, 20min murales/15min processus modèle/2Gio, sans cibles.
Budget proposé non approuvé. STOP pour approbation explicite ; aucun lancement.
La règle de campagne reste abs(moyenne des 3NEAURC−référence)>0,10 pour tout
dataset non-Traffic. [Handoff](FPA_HANDOFF.md).

Les cadrages antérieurs de cette conversation ont été remplacés par le panel
14/SGA seule approuvé ; les rapports datés suivants restent historiques.

<!-- SGA_VALIDATION_20261208 -->
# Fast complete-dataset SGA validation — 8 December 2026

AustralianElectricity all5series, C512/H48/N20, BF16CPU, onebatch5,
original Chronos2.2.2/SGA function bodies. Fixed seeds455555/6/7 give
NE1.476309/1.439834/1.167142 versus published1.180±.591source-std.
Primary proximity threshold|difference|≤.10 FAILS (.296309); same direction
relative to random1, but5sources and a favorable secondary seed do not
establish benchmark reproduction. Original/local tokenizer/decoder parity
exact;12metricrows/15graphs/14400entropies independently checked.
32targeted offline tests pass; no complete suite rerun in this iteration.
600generation-compute paths,200first-stage recovered without redraw after
publication-parent error,400new in resume. Full runtime/bytes in final ledger.
No FPA optimization, dataset/weight download, dependency install or Git write.
Root result/sga_validation_20261208T121843Z/;60min operational wall cap,
12:18:43–13:18:43UTC, model≤30min. Traffic discrepancy remains unresolved;
selection/cherry-picking by authors is an unproved hypothesis.
[Full validation](../reference/FPA_SGA_VALIDATION_20261208.md).
STOP; older dated sections below are historical provenance.

<!-- SGA_PAPER_AUDIT_20261208 -->
# Audit SGA / publication / Traffic — 8 December 2026

Matched BF16 precision diagnostic, same16/seed/batch1: NE1.882997 vs FP32
1.854811; the tested dtype change does not restore better-than-random ranking.
Independent native metrics reproduce12rows/60cells, max9.992e−15.
Offline2×2 equation/code definition grid on all861 yields NE1.695–1.852;
none restores better-than-random performance; all cells retained, no selection.

**Observed:** no prior published-benchmark reproduction; old four fixtures
were graph checks. Independent author-code audit192realgraphs/64sources,
586syntheticchecks; max score error5.684e−14. Replay64×60H32paths,
122880cells: exact entropy/SGA parity, no PAD/EOS support discrepancy.
578offline tests pass143.76s,1Windows atomic-publication warning;
13overlapping handout tests pass5.07s. No confirmed SGA implementation bug.
PaperMini/Traffic NE0.706±0.045std versus old16H32 NE1.960546.
New native lastH24/N20/median20, all861valid of862local sources:
NE1.695276, source-bootstrapCI[1.515352;1.853652]; matchedold16 NE1.854811,
other845 NE1.690472. Panel16 alone is insufficient to explain discrepancy.
Mean20 NE1.697231, discrete1.698023. Exact publication gap unresolved:
batch/RNG, dtype/device/libraries and original revisions not harmonized.
No cross-protocol FPA superiority claim; old local metrics preserved.
All862Traffic IDs now exposed; standard root cohort prevents freshness reuse.
Root result/sga_paper_audit_20261208T103409Z/. Strict original2h wall,
10:34:09–12:34:09UTC maximum, quota pause included. Stop after delivery.
[Full audit](../reference/FPA_SGA_PAPER_AUDIT_20261208.md),
[French brief](../reference/FPA_SGA_PAPER_AUDIT_BRIEF_20261208.md).
Older dated sections below are historical provenance, not run orders.

<!-- SGA_RISK_NIGHT_START -->
# Completed SGA / real-risk campaign — 7 December 2026

[Full scientific report](../reference/FPA_SGA_RISK_NIGHT_20261207.md),
[French supervisor note](../reference/FPA_SGA_RISK_BRIEF_20261207.md).
64 new original-source IDs, four datasets ×16, no technical exclusions;
80 train/32 validation, common fixed natural-N60 forecast, C512/H32/q50/b0.
FPA alone AURC0.896540 vs SGA0.977178 (secondary predefined gain8.25%,
conditional CIΔ[−0.16621;−0.00222], not simultaneous). Primary combo0.861999
vs validation-selected passive0.935994: gain7.91%, CI[−0.16285;+0.01172],
only2/4 datasets favorable: incremental value NOT established. Matched7-feature
700-path FPA/passive Δ−0.000986, CI crosses0: intervention attribution NOT
established. Natural SD alone0.856106; no new candidate chosen after test.
No equal-time control: efficiency NOT established. Negative/near-null controls
are retained; no universal impossibility claim.

Model processes9008.918s (2.50h),230400 new paths, limits5h model/2h30 active/
8h charged wall/30min closure/2GiB. User usage-limit downtime instruction:
only1360.945s verified fully idle excluded; background work remains charged.
Start18:26:51UTC; final timing and preservation receipts in
result/sga_risk_night_20261207T182651Z/. No installations/downloads/Git writes.
567 offline tests pass273.73s,5 Windows atomic-publication retry warnings;
13 overlapping handout tests pass3.50s after priority maintenance.456 compact
reproduction checks,16 numerical refits, independent metrics/eight bootstrap
CIs, max error1.06e−16. Stable scalar variance bug fixed;320 historical windows/
960 positions audited, max B change1.10e−14, historical AURC unchanged.
Entry clean main e80c95655a51ba2646056ca51bbc0b43c8454f83. New commit SHA
unknown until researcher commits. Exact working-tree paths/reasons/selective
staging proposals are in the root GIT_HANDOFF.md. Raw/checkpoints/ZIP ignored.

STOP after delivery. Exactly one proposed next bounded task, NOT launched:
90min offline residual-risk calibration on historical80/32, zero inference,
source crossfit and matched passive capacity. Falsifier: validation gain<5%
or unfavorable majority of predefined source folds. Explicit new researcher
authorization required. Older task gates below are dated provenance.
<!-- SGA_RISK_NIGHT_END -->

<!-- RESULTS_AUDIT_START -->
# Results audit COMPLETE -7 December2026

[Full audit](../reference/FPA_RESULTS_AUDIT_20261207.md),
[GLOBAL current handoff](../reference/FPA_GLOBAL_AUDITED_HANDOFF_20261207.md).
User-authorized45min,start15:37:39UTC,deadline16:22:39UTC. Gram precision
fix confirmed;640 real matrices recomputed,max2.88410e-9;334 decisions
against historical fixed thresholds unchanged.545 offline tests pass156.33s,
13 handout tests3.92s. Historical-source replay2312 pass; corrected-source
31 strict divergences/2312,max3.393e-10,documented; power1152 pass.
Full historical-null recalibration NOT run. Learned-centering term56-146x
population covariance energy atN128 in the specified Gaussian alternatives.
P12 shape indeterminate; known strong-dispersion niche retained. No Chronos
inference,new Monte Carlo campaign,dependency or Git write. Evidence:
result/results_audit_20261207T153739Z/,active_audit.json,REPRODUCE.md,
failed attempts,final receipts,global ZIP. Exactly one next recommendation:
30min abstract/outline,zero experiments,explicit researcher approval;
falsifier requiring absence-of-shape or real transfer from Gaussian success.
STOP. Older recommendations below are dated provenance, not run orders.
<!-- RESULTS_AUDIT_END -->

<!-- SHAPE_POWER_START -->
# Dimensionnement de puissance — terminé, 7 décembre 2026

Suite de 90 minutes explicitement autorisée par le chercheur. Départ
14:56:28 UTC, plafond 16:26:28 UTC, réserve finale 20 minutes. Nouveau dossier
`result/shape_power_sizing_20261207T145628Z/`; anciens résultats préservés.
Deux premiers contextes du manifeste P12, N32/64/128, alternatives graduées
déjà fixées. 199 nuls de calibration et 99 répétitions par scénario/cellule,
soit **5352 expériences simulées terminées dans les six cellules**.
À N128, puissance énergétique maximale 48,48 % et 24,24 %; aucune des douze
alternatives/contexte n'atteint 80 %. La variance sous échelle 0,50 atteint
100/96,97 % à N64 : spécialisation synthétique forte dispersion conservée.
Covariance/t5 restent difficiles, pas de preuve d'absence de forme réelle.
London N32 nul : 6/99 rejets; incertitude de calibration explicite, aucune
garantie conditionnelle de 2,5 % revendiquée pour chaque seuil réalisé.
538 tests offline passent; 7 tests ciblés et 13 du handout passent séparément.
1152 contrôles numériques passent, écart maximal 9,95e-17. Zéro Chronos/Git/dépendance.
[Rapport complet](../reference/FPA_SHAPE_POWER_SIZING_20261207.md),
[note de réunion](../reference/FPA_SHAPE_POWER_BRIEF_20261207.md),
[handoff GLOBAL](../reference/FPA_GLOBAL_UNPUSHED_HANDOFF_20261207.md).
Le handout global couvre les 22 chemins hérités et toute cette suite; sources,
snapshots, statuts exacts, commandes, coûts, préservation et ZIP vérifiés dans
les reçus de clôture de la racine. Ancien ZIP conservé avant rafraîchissement.
Seule recommandation non lancée : revue/rédaction 45min, zéro expérience;
approbation explicite requise. Pas de nouvelle campagne autorisée.
<!-- SHAPE_POWER_END -->

<!-- TRANSLATION_SHAPE_START -->
# Translation et forme — terminé,7 décembre2026; arrêt pour revue

[Rapport complet](../reference/FPA_TRANSLATION_SHAPE_20261207.md),
[note d'une page](../reference/FPA_TRANSLATION_SHAPE_BRIEF_20261207.md).
P12 rétrospectif : B recentré/T brut1,948 %, sous les quantiles97,5 % des deux
nuls empiriques2,173/2,235 %.0/12 séries passent les deux contrôles; faible
puissance simulée documentée, pas de preuve d'absence de forme. R20 suggère
un résidu sous seul nul poolé,4/20; pas une réplication prospective.
AR sans gain global; famille flexible R20→P12 défavorable globalement mais
7/12 améliorations ponctuelles et trois datasets favorables en moyenne;
échec dominé par l'extrapolation d'un token londonien rare. Aucun réajustement
du candidat après observation. London T000624/token2078 reste dans l'analyse.

Résolution brute U K9 :21,64/86,45/94,81 % pour top/quantiles/DP; références
croisées historiques préservées. Rétention de forme P12 suspendue au bruit.
SGA :0/37 fenêtres communes,974 CSV vérifiés; aucun classement substitué.
32 sources,166400 chemins réutilisés,24493 expériences simulées complètes,
2312 contrôles de reproduction.531 tests offline passent en82,56s.
Défaut du nouvel affichage de rétention corrigé en review_v2, v1 conservée;
scores/verdict P12 inchangés. Aucun bug scientifique hérité confirmé.

Racine `result/translation_shape_20261207T102337Z/`; `active_review.json` désigne
la v2, protocole/splits/raw checksums/nuls/matrices/diagnostics et journaux
reproductibles conservés.0 inférence Chronos, dépendance ou écriture Git.
Plafond 5h, deux interruptions Codex excluent 8571,037376s d'inactivité;
calculs de fond comptés, échéance ajustée 17:46:28,037376 UTC. Deux reçus de
pause et plans précédents préservés. UTC/coûts/empreintes et préservation :
`complete.json`, `delivery_verification.json`, `GIT_HANDOFF.md`.
Une seule recommandation non lancée :90min de dimensionnement de puissance
offline N32/64/128,0 modèle; gate d'approbation chercheur avant toute suite.
<!-- TRANSLATION_SHAPE_END -->

<!-- NIGHT_SPECIALIZATION_START -->
# Night specialization COMPLETE — STOP for researcher review,7 December2026

[Full report](../reference/FPA_NIGHT_SPECIALIZATION_20261206.md),[French brief](../reference/FPA_SPECIALIZATION_MEETING_BRIEF_20261206.md).
Prospective resolution:reproduite dans ce panel.12 new original IDs,four datasets;benchmark12 same sources,8reps/5methods,2xN32/token references38400paths. K9 quantiles retention87.78 % vs top22.61 %;paired delta B/T1.726pp,source95%[0.927;2.663]pp,12/12 positive. Same-B_G RMSE gain-26.80 %, intervalle descriptif conditionnel [-188.47 % ; 53.84 %], fraction bootstrap définie 70.19 %, contre natural_ht_centered;full-target quantile is a biased proxy,12.62 %, intervalle descriptif conditionnel [-99.58 % ; 56.98 %], fraction bootstrap définie 79.74 %, contre natural_ht_centered. No forecast/calibration claim.
503 final offline tests pass. Fractional-label guard fixed,old R/C metrics unchanged. All raw objects,failed attempts,source/cost freezes,full token matrices and reproduction remain in `result/specialization_night_20261206T181706Z`. Actual final UTC/resources/Git status/ZIP hashes in its complete/delivery receipts. Historical gates unchanged. No Git writes;source commit is not raw backup. Exactly one next bounded recommendation in report,not run;researcher review/approval gates any next stage.
<!-- NIGHT_SPECIALIZATION_END -->

# Prospective replication COMPLETE — STOP for researcher review,6 December2026

Resolution: **replicated_in_this_panel**. Full-target efficiency: **indeterminate**.
[Full report](../reference/FPA_PROSPECTIVE_REPLICATION_20261206.md),[French brief](../reference/FPA_REPLICATION_MEETING_BRIEF_20261206.md).
20 new original IDs/four datasets;16 benchmark IDs are reused,not extra sources.
2xN64/positive-q50 token,b0,C512/H32,strict22;full31 suffix secondary. Eight actual
repetitions per sampling plan; natural3 estimators share the same raw draws.
Primary loss/T=4.076%,source95%[1.591%, 7.096%],
conditional-MC95%[3.999%, 4.156%]. Candidate gain=-7.053%,
interval[-58.9%, 11.98%];cost compliance100%.
No efficiency contribution is supported: the candidate has7.05% higher observed
RMSE and0/4 favorable datasets. The frozen conservative label remains indeterminate.

R=`result/replication_prospective_20261206`. Protocol/source freeze,raw sample/case indexes,collection audit,
measurement/analysis complete markers,reference/cost controls and reproduction
verification live there. Scientific outcome assertions come from finalized saved
outputs,not the protocol description. Added residual test is explicitly post-freeze
outcome-blind secondary; primary gates/grid unchanged. Old studies are preserved.
Benchmark collection includes a dated outcome-blind technical amendment to batch
rounding; original pilots/seeds/gates are retained and failed/restart costs charged.
The independent resolution references are unaffected. See the report for scope.

330,536 saved new paths including development;
304,600 prospective. Model-process actual11217.682s,
peak contained memory1.636GiB. Overall ceiling8h,model4h,offline90min,2GiB;
start12:26:21UTC,deadline20:26:21UTC. Report assembly2026-12-06T17:21:52.702702+00:00,elapsed4.93h;
final UTC/resource/export/preservation results are in R/complete.json and receipts.
434 offline tests pass in139.43s; all failed/timeout attempts remain
charged. Unpersisted historical microbenchmark in-flight paths have no exact count;
finalized raw paths are not duplicated. No downloads,dependencies,training,cloud/GPU.

Scope: one checkpoint,q50,one first fork,local deterministic panel;unknown sensor
correlations;finite reference/bootstrap boundary uncertainty. B is energy-based
token dependence;correct coarsening preserves the marginal forecast law. No real
future forecast/calibration gain,intrinsic nonlinearity or new statistical theorem
is established. Novelty clearance remains incomplete. Earlier common0/9,B1NO-GO
and geometry negatives concern different targets and remain unchanged.

Branch `main`; pre-user-commit HEAD `2dfb05c6bde4ed7c3c86ed3be253b24241972765`. Exact git status --short, path reasons,
untracked-artifact warnings and selective staging suggestions: R/GIT_HANDOFF.md.
Only the researcher stages,commits,pushes;new SHA unknown until they commit.

Exactly one next bounded recommendation,NOT RUN:45min researcher/supervisor review,
0 new compute/model. Falsifier: primary overlap or unsupported claim prevents a
defensible empirical paper frame;revise before further work. Researcher approval
defines any next writing/experiment. STOP;unused budget authorizes no expansion.


## Earlier completed task snapshots

# Project status - 5 December 2026

## Current task - global unpushed-work handoff complete

[Global handoff](../reference/FPA_GLOBAL_UNPUSHED_HANDOFF_20261205.md) covers every
pending source change across B1, temporal propagation, numerical information,
saved-state topology, layer replay and framing. Entry60 dirty paths become61
because this handoff adds one canonical report:10 modified tracked files,
51 new files, no deletions, empty staging index. The global source ZIP includes
all61 final file contents and hashes, a tracked-file patch, exact status, selected
scientific manifests and the refreshed ChatGPT review ZIP. Exact location/index:
`result/global_unpushed_handoff_20261205/`.

Observed Git state: local main, cached origin/main and live GitHub main all at
b279a89a577d913573ef6cbe9f4725da7c628ad3; live GET18:44:12UTC and branch-list
GET18:46:02UTC on5 December2026. Only main exists locally/remotely; no local
commits outside remote-tracking refs. All pending work is uncommitted. No Git
write, remote-tracking update, inference, scientific recomputation, download or
dependency change was performed. Researcher adoption of the proposed paper frame
remains pending; no earlier experimental gate is reopened.

Entry inventory:109,778 ignored files, including82,189 result files/2,469,853,493
bytes and14 source-data files/867,704,608 bytes. All26 old result roots are indexed;
raw arrays/datasets/model weights remain outside the source bundle. Historical
scientific artifacts/source reports are preserved; generated handout copies are
refreshed. Pinned model cache can reside outside this workspace and needs separate
availability checks on a destination machine. A source commit is not a data backup.

Historical validation remains408 full-suite passes on4 December and11 framing
export tests on5 December. This handoff reruns only relevant export-maintenance
checks after priority maintenance; actual receipt/hash/source ZIP results are in
the new verification/complete markers. Known inherited DECISIONS.md:329 trailing
space and line-ending notice are retained to preserve append-only provenance.

One next bounded recommendation, NOT RUN:30-minute researcher review of the
global source snapshot and selective staging groups, zero model/new science.
Falsifier: missing prerequisite, unexplained hash/status mismatch, unsupported
scientific statement or private/raw file in the chosen set; resolve before
staging. Researcher selects hunks/files and performs all commit/push operations.
New commit SHA unknown until they commit. Exact path reasons/selective commands:
NEW/FILES_AND_STAGING.md. No experiment or inference is authorized.

## Earlier completed task - paper framing review,5 December2026

**Recommended framing: empirical measurement of numerical token dependence and
information lost under branch coarsening in Chronos-T5-mini.**
[Framing review](../reference/FPA_PAPER_FRAMING_REVIEW_20261205.md),
[French meeting brief](../reference/FPA_PAPER_FRAMING_BRIEF_20261205.md),
[current handoff](FPA_HANDOFF.md). This is a Codex recommendation; no researcher
adoption or supervisor agreement is invented. Exact review evidence/closure:
`result/paper_framing_review_20261205/`.

The researcher authorized the previous30-minute review recommendation. No model
calls, new paths, fitted models, metrics, permutations, resampling or other new
scientific computations were run. Existing finalized tables/reports were read,
and primary-source novelty was checked. Required document/hash/export maintenance
is recorded separately. All58 entry-dirty paths were backed up; historical reports
and sealed evidence roots remain unchanged. No Git writes.

Observed evidence retained: same-draw coarse/full comparisons in five adaptive
references; full raw dependence only0.26-3.80% of energy dispersion. Coarse
information precision is favorable in five fixed contexts at comparable measured
cost, but two descriptive intervals include no gain; full-token efficiency is
unestablished. Common-token0/9 and the failed geometry gate remain visible.
The recommended central contribution is an empirical resolution finding, not a
new distance, kernel sensitivity index, causal mechanism or forecast improvement.
The primary-source review adds established kernel distributional-sensitivity
prior art (Da Veiga2021); one close OpenReview submission remains inaccessible.
Novelty is not cleared and no first-method claim is supported.

The full408-test suite is a historical layer-replay result, not rerun here.
11 handout maintenance tests pass in4.71s after report-priority maintenance;
actual receipts are in the new closure record. No inference budget is reopened.
Exactly one next bounded recommendation, NOT RUN:60-minute writing-only draft of
introduction and measurement section using this scoped framing and existing
sources;0 model/paths/new scientific computations. Falsifier: primary-source overlap
or unsupported generality leaves no defensible empirical distinction; revise the
claim first. Gate: researcher adopts or revises the framing before that task.

## Earlier completed phase - final layer replay, 4 December 2026

**Decision C: stop geometry/topology as a central contribution for now.**
[Full report](../reference/FPA_LAYER_REPLAY_SPRINT.md),
[French brief](../reference/FPA_LAYER_REPLAY_BRIEF_20261204.md),
[current handoff](FPA_HANDOFF.md). New root: `result/whitebox_layer_replay_20261204/`.
The final supplied sections7-15 explicitly authorize300 cumulative model seconds,
600 additional offline seconds and zero new paths, same8 sources only.
**No further model inference is authorized after this replay.**

Actual:8 previously inspected sources/four datasets, b0/4/9,120 original candidate
queries,96 labeled alternatives. All four decoder blocks and separate final norm
captured after the forced token, width384;888 parity checks pass with exact q50
support and combined atol/rtol3e-5. One shared encoder/source and full-prefix/KV
conditioning verified. Model process15.809s/300s;0 new paths. No downloads,
dependencies, training, cloud/GPU, new datasets/cohort or Git writes.

Observed: no G2 achieves10% continuous RMSE gain versus strong numeric+simple
geometry in3/4 held-out datasets. Block0 has favorable full-pool dataset D RMSE
.272441 versus.280244 and regret.019041 versus.087095. After excluding the rare
influential token, both worsen (.261453 versus.256605; .022108 versus.020378).
Without all24 deliberate extremes, Numeric RMSE=.036197 versus multilayer.042642.
H0=MST predictions exactly; no positive H1 in120 normalized layer-clouds/pool.
Small favorable secondary source/AR1 exceptions remain in the report. Suggested
explanations are numerical ordering, rare extremes and limited label coverage;
no causal mechanism or universal geometry-null is established. All ranking is
within-prefix, then source-balanced; independent N20 blocks are noisy (median D
rank agreement.4). Only45/96 alternatives have q50>=.05. Importance stays separate.

408 offline tests pass in80.95s, five new hook/source-balance checks; export tests
and hash/preservation audits have separate receipts. All failures and storage/
interruption closure addenda are retained. The same cumulative600s applies to
remaining offline closure, with model allowance0; exact costs,150s conservative
maintenance reserve and final bytes/UTC are in the new ledger/complete marker.
Prior sealed runs/reports and50 inherited dirty paths are preserved.

The earlier suggested numerical-information/coarsening paper framing remains
unconfirmed on transferable full-token efficiency. Exactly one next recommendation:
30-minute researcher/supervisor review of both reports, zero compute/model/paths.
Falsifier for method/efficiency framing: no defensible novelty or full-token gain
at matched total cost in completed evidence; then use measurement/characterization.
Researcher decides framing/next task; no automatic expansion. Branch main,
pre-user-commit HEAD b279a89a577d913573ef6cbe9f4725da7c628ad3, empty index;
58 dirty paths,50 inherited. Exact status/selective suggestions: NEW/GIT_HANDOFF.md.

## Earlier completed iterations

## Latest completed iteration - 4 December2026

**Suggested central contribution: numerical information and branch resolution. STOP for researcher review.** See [full report](../reference/FPA_CENTRAL_CONTRIBUTION_SPRINT.md), [French brief](../reference/FPA_CONTRIBUTION_SUPERVISOR_BRIEF_20261204.md), and current [handoff](FPA_HANDOFF.md).

Actual work:33 context-only deterministic queries;9 new-source common-alternative cases;4 fixed historical contexts with fresh paths;5 of the9 contexts reused for eight-repetition precision and full-support reference.958 new ensembles,43,360 stochastic paths,13 distinct collected original-series identities. Local pinned Chronos-T5-mini,1,562.67 model-process seconds.392 offline tests pass in117.94s. No download, dependency change, training, cloud/GPU or Git mutation.

Observed: prospective common-alternative ED IUT/Holm10 gives0/9; its continuation gate fails and no expansion ran. Historical full-coarse four-law IUT/Holm320 gives17/320 atb0 (b4:11,b9:10; separate families). Full-support adaptive references force all50 q50 tokens2xN32 at each of five fixed contexts:5/5 four-law Holm5 rejections, raw information/dispersion0.26-3.80%. Coarse partitions miss substantial residual dependence; historical2.284% is only a lower endpoint. Coarse G/A/residual estimation has lower observed variance than natural poststratification in5/5 fixed contexts at comparable measured cost; descriptive variance-ratio intervals still include no gain in2/5. This does not establish full-token or real-forecast utility. All4 named old cases reject four laws with fresh draws, including the former non-rejected Weather persistence control; rare reversal remains uncertain in its held-out late block. Descriptor augmentation transfers inconsistently.

The full-token extension was an explicit adaptive measurement-completeness check under the broad research authorization, not a separately invented approval or a restart of the failed common-token arm. Its exact grid, additional1200s model/600s offline ceiling and stopping gate are in `result/contribution_sprint_20261204/full_token_reference_addendum.json`. Original primary gates and all negative findings remain.

Preservation audit:78,685 old artifact size/mtime entries unchanged, scientific-source and dataset hashes unchanged; all958 raw token dequantizations/conditioning checks exact; no new-new or new-historical H1 effective32 RNG alias. All failed attempts, source snapshots, raw manifests and costs are retained in the new result root. See `preservation.json`, `sample_manifest_index.csv`, `raw_collection_receipts.json`, `computation_ledger.json`, `complete.json`. No logits or activations captured, no observed-future values used. Generated handout copies are disposable and ignored.

The strongest current paper narrative is **suggested**, not a generic turning-point, nonlinear mechanism or forecasting/calibration claim. The B1 event-estimation NO-GO is unchanged. Exactly one proposed follow-up:12 fresh IDs, full-support FPA versus strong natural estimators at matched measured cost, <=90min local model/45min offline/0.2GiB, with the frozen falsifier in the report. Not run; researcher approval required. No scientific blocker prevents review; full-cohort/full-estimand utility and publication novelty remain unresolved.

## Earlier status and execution history


**Temporal propagation sprint completed; STOP for researcher review.**
Read the [four-finding report](../reference/FPA_TEMPORAL_PROPAGATION_SPRINT.md),
[French supervisor brief](../reference/FPA_TEMPORAL_SUPERVISOR_BRIEF_20261203.md)
and [handoff](FPA_HANDOFF.md). The preceding
[B1 NO-GO](../reference/FPA_DECISIVE_B1_SPRINT.md) and earlier scientific reports
remain unchanged. The16 entry worktree changes are backed up under
`result/temporal_propagation_20261203/before_worktree/`.

New evidence: `result/temporal_propagation_20261203/`. Verified320 finalized H1
windows, distinct original-series identities within datasets: London64,
Electricity64, Weather64, Pedestrian32, Traffic96. Audited13,600 ensembles,
386,560 saved H32 paths, manifest hashes/prefixes/forced values/RNG identities.
Effective32-bit seeds unique within these objects; uniqueness does not prove
independence. G0/G1 and A0/A1 each N20; **one** N20 null/position remains shared.
Natural and extra-MC groups remain separate. No observed-future target used.
Historical candidates are greedy + three probability-ranked alternatives +
one deliberately distant numeric token within q50 support, not top5 by probability.

Primary plan frozen before H1 outcomes: one alternative/source selected on
block0 max min3 ED, strict22 steps after the forced token; block1 direct
whole-path law tests versus unchanged G, persistent G+J, and context AR1.
19,999 permutations, ED IUT max-p/Holm320; W1 separate secondary family.
**Observed:**107/320 ED rejections,102 W1,96 both. Dataset ED counts31/64,
33/64,9/64,6/32,28/96. This is sampling-block separation on an already
inspected cohort, not prospective confirmation or a prevalence estimate.

**Observed qualification:**94/107 ED-positive choices have q50<.01;
106/107<.05. Median q50=.001207, |J|/IQR=.728, joint greedy-prefix/token
probability5.80e−7. Only16 positives use upper-edge4095. Large conditional
effects need not matter naturally. Five discovery maxima are shown including
two validation failures. Simple-compatible and near-null controls retained.
The post-primary source-design audit finds101/107 ED positives among deliberate
extremes (262 such primary choices), six among probability-ranked choices
(58 selected). Late ED splits22/2. This does not test all2,880 probability-ranked
candidates or establish broad effects among common decisions.
Electricity T000292/b0 is the sole q50≥.05 primary positive: J/IQR=−.1501,
ED/W1 Holm p=.016, larger negative mean response then recovery in both blocks.
Its added plot is explicitly post-hoc. Late ED passes while late W1 does not.

**Observed:** explicit post-primary exploratory late15…22 tests retain24 ED/
20 W1 rejections, all24 ED inside the original107; no reselection. Raw W1 grows
in2,017/3,840 alternatives per block and630/960 distinct shared-null controls
in block1. One reversal diagnostic passes Holm with pointwise bootstrap
intervals in both blocks, but remains rare/exploratory; no general mean-null
FWER, phase classification or amplification claim. Centered/variance,
null-subtracted and probability-weighted scores remain descriptive.

**Observed:** source-balanced leave-dataset-out OLS using J/position/context
versus adding q50/entropy/prefix/binwidth improves in2/5 datasets for IQR
targets and1/5 for std. No transferable selector, new representation,
forecasting/calibration or efficiency gain established. **Suggested:**
Direction3, targeted common-branch dynamics, not a ready methodological Paper1.

Historical parity:4,864 old distance values/705 profiles within3e−16;
2,560 existing H1 feature values within5.94e−15. Old estimands/conclusions kept;
N40-vs-N20 feature parity-only. New primary distances match N20.
`h1_v1/`, `review_v3/`, `late8/`, `figures/`, `simple_case/` have complete
markers/checksums. Finalized window tests in `review_v1.pending/windows/`
are preserved/reused. Two failed summary attempts/source versions remain;
SciPy helper/read-only weights fixed without installing anything.
**374 offline tests pass in116.94 s**, including16 new mathematical checks.

**0 new pretrained-model seconds/paths**, no download, dependency, cloud/GPU
or training. Science/tests before first export total1,234.56 seconds, subsequent
policy audit41.48 s, plus300-second conservative inspection reserve, within
7,200 s. Export and supplementary plotting also charged. Exact supervised
costs and conservative new bytes including backups/failed attempts/exports:
`computation_ledger.json`, `handout_verification.json`; ceiling0.1 GiB.
`preservation.json` checks historical artifacts and pre-existing scientific
files. No remaining authorization to spend unused budget or launch inference.

Exactly one next bounded recommendation, **proposed and unexecuted**:10 new
IDs/two per dataset, context-only selection, b0 highest-q50 non-greedy token
with q50≥.05; G/A/N each2×N50,3,000 paths, fixed22 ED/IUT/Holm10. Proposed
cost≤30 min total local model process/30 min offline/0.1 GiB. Freeze a
continuation gate≥3/10 primary rejections across≥2 datasets; otherwise stop
this common-branch extension without claiming equality. Explicit researcher
approval required; report details power/eligibility and stopping limits.

Branch main, pre-user-commit HEAD
`b279a89a577d913573ef6cbe9f4725da7c628ad3`, same verified GitHub main. Worktree
already dirty at entry; this sprint and B1 remain uncommitted. New SHA unknown
until researcher commit. Only the researcher operates Git writes.
Exact status/path reasons/selective staging: NEW/`GIT_HANDOFF.md`.
Data/results/checkpoints/handout/ZIP remain ignored/local.


### Active2026-12-04 contribution sprint

Researcher now authorizes7?8h experiments. Frozen plan/pool/source copies: `result/contribution_sprint_20261204/`.33 new-ID context candidates (8/8/8/1/8); no model calls yet at freeze. First context-only pool attempt failed because pedestrian supply is one; failed runtime retained/charged. Pre-outcome feasibility revision retains the shortage and original Holm10 family. Deadline17:10UTC, <=2h cumulative local pinned-model work, <=3h offline, <=0.1GiB. Code/test/scientific results pending; prior completed reports remain evidence.
