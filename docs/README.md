# Documentation FPA / Chronos

Pour comprendre et reprendre le projet, lire **l'objectif, le statut puis le
handoff**. Les six documents actifs ci-dessous font autorité pour le workflow
courant. Les rapports et archives ne constituent pas des ordres d'exécution.

**Dernière itération terminée —3 décembre2026 :**
[sprint méthodologique](reference/FPA_METHODOLOGICAL_SPRINT.md),320 H1/29 H2
réanalysés offline, corrections de mesure/cible/coût, et huit fenêtres de
faisabilité white-box sans nouveau trajet. Pas d'avantage pratique robuste A
ou B2; signal B1 limité à l'événement tardif E3 et aux partitions simples.
346 tests passent. STOP pour revue chercheur; aucune campagne prospective
lancée. L'audit précédent reste une référence historique distincte.

## Documentation active — docs/research/

| Question | Source de vérité |
| --- | --- |
| Quel est l'objectif scientifique ? | [Objectif et contributions candidates](research/FPA_NORTH_STAR.md) |
| Quel protocole utiliser ? | [Protocole expérimental](research/FPA_PROTOCOL_EXPLORATORY.md) |
| Qu'a-t-on réellement exécuté et appris ? | [Statut et limites](research/FPA_STATUS.md) |
| Où reprendre et quelle est la prochaine étape ? | [Handoff](research/FPA_HANDOFF.md) |
| Quelles décisions ont été validées ? | [Journal chronologique](research/FPA_DECISIONS.md) |
| Comment travailler entre chercheur, Codex et ChatGPT ? | [Workflow](research/README_WORKFLOW_V2.md) |

La **campagne H1/H2 du26–27 novembre2026 est terminée** :320 H1 et29 H2 complets,
audit et320 tests validés lors de la campagne. Aucun gain primaire robuste
démontré par le classement log-Ridge testé; cela n'établit pas l'absence
d'information FPA. L'[audit du3 décembre](reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md)
précise résultats secondaires favorables, limites des tests et erreurs de portée.
Appariement primaire H2 manqué et dépassement de temps restent explicites.
Revue chercheur avant toute suite.
L'autorisation originale, ses plafonds et son arrêt sont conservés dans
[la tâche courante](../codex-prompts/CURRENT_TASK.md).

## Documentation de référence — docs/reference/

- **[Rapport courant : sprint méthodologique et comparaison M1–M7](reference/FPA_METHODOLOGICAL_SPRINT.md)**.
- **[Campagne précédente : valeur incrémentale et estimation d'événements](reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)**.
- **[Audit du3 décembre : biais, erreurs et portée des conclusions](reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md)**.
- [Itération exploratoire précédente, terminée](reference/FPA_EXPLORATORY_BENCHMARK_AND_FINDINGS.md).
- [Lot précédent terminé : baselines directes et N60](reference/FPA_EXTENDED_BATCH_REPORT.md).
- [Analyse précédente : précision MC du pilote](reference/LOCAL_PILOT_OFFLINE_ANALYSIS.md).
- [Rapport original : pilote multi-séries et calibration](reference/LOCAL_PILOT_REPORT.md),
  [sélection, tests et preuves](reference/LOCAL_PILOT_EVIDENCE.json).
- [Hypothèses et explications concurrentes](reference/FPA_HYPOTHESES.md),
  [sources scientifiques](reference/FPA_REFERENCES.md).
- [Définitions des métriques](reference/CHRONOS_METRICS.md),
  [audit mathématique](reference/CHRONOS_MATH_AUDIT.md),
  [contrats techniques](reference/FPA_TECHNICAL_GATES.md).
- [Benchmark Prompt 2](reference/BENCHMARK_REPORT.md),
  [preuves originales](reference/FPA_PROMPT02_EVIDENCE.json),
  [addendum de sérialisation N20](reference/FPA_PROMPT02_EVIDENCE_ADDENDUM.json),
  [tests de ce benchmark](reference/FPA_PROMPT02_TESTS.txt).
- Rapports scientifiques : [Phase 1](reference/CHRONOS_PHASE1.md),
  [Phase 2 terminée](reference/CHRONOS_PHASE2.md),
  [Phase 3 : contrôles offline et ancien design](reference/CHRONOS_PHASE3_DESIGN.md).
- [Guide pratique](reference/README_CHRONOS.md),
  [structure du code](reference/PROJECT_STRUCTURE.md),
  [tests](../tests/README.md), [figures](reference/CHRONOS_FIGURES_GUIDE.md).

## Archives — docs/archive/

[Anciens travaux et preuves de maintenance](archive/) : plans remplacés,
prompts terminés, notes historiques et audits. Ils conservent leur provenance
et ne gouvernent pas le travail actuel. Les anciens chemins dans les manifestes
figés décrivent leur instantané d'origine. Les données et résultats n'ont pas
été déplacés.

## Transmission à ChatGPT

`docs/chatgpt-handout/CHATGPT_HANDOUT.md` et `docs/chatgpt-handout.zip` sont
des copies locales jetables, ignorées par Git. Les régénérer avec :

```powershell
.venv/Scripts/python.exe scripts/maintenance/prepare_chatgpt_handout.py
```

Le générateur exporte les documents actifs et les références nécessaires,
avec des liens vérifiés. **Les archives ne sont pas exportées automatiquement.**

