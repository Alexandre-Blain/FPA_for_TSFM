<!-- CONTEXT_PANEL_20261210 -->
## Terminé : extension bornée du pilote D0:8, 10 décembre 2026

London T002788 (64/64) réutilisé ; Electricity Hourly T000091 (58/64) et
Traffic T000289 (24/64) arrêtés proprement au plafond de temps. Total :
146 paires extérieures, 2 336 suffixes conditionnels et 58 400 positions.
Les D observés sont positifs ; les RSE descriptives sont 16,85 %, 20,98 % et
42,54 %, sans IC calibré ni inférence de population. Parités réelles, audit
des entrées/seeds et revue indépendante des deux premières unités par contexte
passent. Analyse sans nouveaux appels modèle.

Temps modèle cumulé avec le pilote : 1 793,03/1 800 s. **18 tests ciblés hors
ligne passent en 5,83 s.** Résultats, décompositions, reçus et limites dans le
[rapport](../reference/FPA_SEQUENTIAL_CONTEXT_PANEL_20261210.md) et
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
Dernière mission terminée : [validation séquentielle hors modèle](../reference/FPA_SEQUENTIAL_VALIDATION_20261209.md).
A–D, zéro nouvelle inférence ; synthétique et développement séparés.
STOP pour décision du chercheur ; pilote réel seulement proposé.
Les anciens blocs de lancement ci-dessous sont historiques.

<!-- SEQUENTIAL_NIGHT_END -->

<!-- SGA_NATIVE_PAIR_20261209 -->
Etat actuel : deux CLI auteur directs en cours,
Traffic455556 puis FRED-MD455555, Chronos-T5-Mini. Aucune capture modele
personnelle ; sauvegardes auteur. Pas de plafond de calcul pour ces deux jobs.
[Rapport](../reference/SGA_TRAFFIC_FRED_20261208.md). Assistant arrete apres
lancement ; ancienne campagne instrumentee suspendue. Les etats suivants
sont historiques et ne commandent aucune extension.

<!-- SGA_ADVERSARIAL_AUDIT_20261209 -->
État actuel : [audit contradictoire SGA/Traffic](../reference/SGA_ADVERSARIAL_AUDIT_20261209.md),
contrôle natif terminé puis vérification hors modèle. NEAURC1,640621 contre
0,706 publié ; code/données actuels et nos calculs concordants, environnement
exact du papier et variance intergraines non établis. Campagne suspendue.
STOP pour revue chercheur ; aucun nouveau modèle/dataset/grainage lancé.
Les états suivants conservent leur portée historique.

<!-- SGA_TRAFFIC_FRED_20261208 -->
Étape active : [Traffic puis FRED complets/trois graines](../reference/SGA_TRAFFIC_FRED_20261208.md),
explicitement approuvée24h murales/20h worker/2Gio/12Gio. Génération en cours ;
arrêt après FRED même si seuil passant. Les états d'attente ci-dessous sont historiques.

<!-- SGA_PILOT_SCORING_20261208 -->
Score natif du lot sauvegardé : NEAURC1,382386 sur Traffic64/graine455555,
bootstrap source std0,256300 ; zéro nouvelle génération. Réplication complète
non réalisée. [Addendum](../reference/SGA_NATIVE_PILOT_20261208.md).
Budget Traffic+FRED complets/trois graines demandé ; STOP avant nouvelle inférence.

<!-- SGA_NATIVE_PILOT_20261208 -->
Étape courante : [pilote natif Traffic64](../reference/SGA_NATIVE_PILOT_20261208.md),
graine455555/deux N20, cibles non décodées ;20min murales/15min modèle/2Gio.
Autorisation « ok go » limitée à ce pilote. Revue puis arrêt avant extension.
La préparation zéro inférence ci-dessous conserve sa portée historique.
Pilote terminé :789,515s worker/9,442Gio engagés ; revue hors modèle conforme.
STOP pour budget Traffic+FRED trois graines, avec arrêt humain après FRED à ajouter.

<!-- SGA_PREPARATION_20261208 -->
Préparation courante : [SGA Mini / 14 datasets](../reference/SGA_PREPARATION_20261208.md),
[configuration](../../configs/sga_reproduction/README.md),
[handoff](FPA_HANDOFF.md). Données/env prêts pour revue de budget,
aucune nouvelle inférence. STOP avant lancement ; les sections datées
suivantes préservent les expériences antérieures.

<!-- SGA_VALIDATION_20261208 -->
Latest completed fast SGA validation: [full AustralianElectricity](../reference/FPA_SGA_VALIDATION_20261208.md).
All5series, original function bodies,3fixedseeds, primaryNE1.476 versus1.180;
proximity gate fails, source/decoder/graph checks pass. No automatic follow-up.
Older dated sections below are provenance, not current execution instructions.

<!-- SGA_RISK_NIGHT_NAV -->
# Latest completed campaign: SGA and real-risk prediction

[Scientific report](../reference/FPA_SGA_RISK_NIGHT_20261207.md), [French one-page brief](../reference/FPA_SGA_RISK_BRIEF_20261207.md).
64 new sources/four datasets; FPA alone beats SGA in a predefined secondary
contrast, primary incremental gain beyond passive controls remains unestablished.
No intervention-attribution or efficiency claim.567 offline tests pass;456
compact reproduction checks. [Executive handoff](FPA_HANDOFF.md).
STOP for researcher review; no automatic follow-up. Previous dated reports
below preserve historical findings and are not current execution instructions.
<!-- SGA_RISK_NIGHT_NAV_END -->

<!-- RESULTS_AUDIT_START -->
# Current completed results audit -7 December2026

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

Current completed task: [90-minute offline power sizing](../reference/FPA_SHAPE_POWER_SIZING_20261207.md) and [GLOBAL handoff](../reference/FPA_GLOBAL_UNPUSHED_HANDOFF_20261207.md). Six cells complete, no new model draws; stop before any further experiment. [Executive handoff](FPA_HANDOFF.md).

Previous completed task: [7 December offline translation/shape](../reference/FPA_TRANSLATION_SHAPE_20261207.md), [French meeting brief](../reference/FPA_TRANSLATION_SHAPE_BRIEF_20261207.md). P12 indeterminate under fitted empirical nulls; low power, historical results preserved. [Handoff](FPA_HANDOFF.md). Stop at researcher review; no automatic next stage.

Previous completed task:[6 December prospective replication](../reference/FPA_PROSPECTIVE_REPLICATION_20261206.md),[French meeting brief](../reference/FPA_REPLICATION_MEETING_BRIEF_20261206.md). The eight-hour mission ends with separate resolution/efficiency decisions,raw audit and handout. [Handoff](FPA_HANDOFF.md) records the researcher-review gate;no automatic expansion.

# Workflow de recherche

Earlier task: [global unpushed-work handoff complete,5 December2026](../reference/FPA_GLOBAL_UNPUSHED_HANDOFF_20261205.md).
All six pending iterations/source changes and ignored-evidence dependencies are
indexed. Read-only Git/live remote verification, source snapshots, manifest/hash
checks and exports only. [Handoff](FPA_HANDOFF.md) records the researcher-only
selective staging review gate. No inference or new scientific work authorized.

Latest completed iteration: [4 December numerical-information and branch-resolution sprint](../reference/FPA_CENTRAL_CONTRIBUTION_SPRINT.md). The [current handoff](FPA_HANDOFF.md) records actual gates, preserved source/runtime evidence and the next approval boundary. Earlier reports remain provenance; launcher availability never authorizes inference.


L'index documentaire unique est [docs/README.md](../README.md).
Il distingue six documents actifs, les références et les archives.

1. **État local.** Codex lit l'objectif, le statut, le journal de décisions,
   le protocole et le handoff. Les manifestes et objets expérimentaux complets
   prévalent sur les résumés narratifs.
2. **Autorisation.** Le chercheur définit la tâche, les cellules ou ressources
   permises et les critères d'arrêt. La tâche actuelle est
   [la mission bornée et son état courant](../../codex-prompts/CURRENT_TASK.md); son état d'exécution
   est tenu dans le [statut](FPA_STATUS.md).
   Aucun ancien prompt archivé ne vaut autorisation.
3. **Travail.** Codex implémente, teste et exécute seulement le périmètre autorisé.
   Les résultats complets sont publiés atomiquement; les analyses lisent des
   instantanés immuables. Les fichiers historiques ne sont pas régénérés.
4. **Handoff.** Mettre à jour le statut et le handoff; ajouter seulement les
   décisions réelles au journal. Les définitions scientifiques restent dans
   le protocole, les détails d'un résultat dans son rapport.
5. **Git et revue.** Le chercheur seul stage, commit et push. Codex fournit les
   changements et tests. ChatGPT relit le handoff, le rapport courant et ses
   preuves; les fichiers du Projet sont des instantanés, pas un miroir du disque.
6. **Suite.** Une revue scientifique détermine la prochaine tâche autorisée.
   Aucun élargissement automatique du pilote à une campagne.

Après chaque étape terminée, régénérer le handout avec
`scripts/maintenance/prepare_chatgpt_handout.py`. Il contient les sources actives
et références utiles, sans archives. Les copies sont remplacées après contrôle
des hashes; un fichier inattendu ou modifié manuellement bloque leur suppression.
Le mode `--check-links` vérifie les liens locaux sans modifier les documents.
L'option `--review-assets` joint uniquement les PDF/PNG/CSV scientifiques
explicitement nommés sous `result/`; ces pièces sont hashées et renouvelées
avec le handout, sans import automatique des anciennes sorties.

Pour ChatGPT, utiliser les [instructions du Projet](../../project-chatgpt/PROJECT_INSTRUCTIONS.md).
Les hypothèses et rapports utiles sont accessibles depuis l'index; ne pas
réimporter systématiquement tous les anciens plans et audits.
