# Handoff — audit des biais terminé, 3 décembre 2026

**STOP : aucune nouvelle campagne ou inférence autorisée.**
Commencer par l'[audit des conclusions](../reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md),
puis le [rapport corrigé](../reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md).
Le handout `docs/chatgpt-handout.zip` contient les documents et CSV/PDF de revue.

## Ce que l'audit change

La conclusion doit porter sur le **classement log-Ridge figé**, pas sur une
absence générale d'information FPA. Le test H1 interne à quatre datasets
ne pouvait jamais rejeter à5% (minimum0,0625); H2 a la même limite statistique
et surtout un appariement primaire manqué (MC/Neyman temps1,879).
Le résultat secondaire favorable Weather MAE/IQR du sous-ensemble,
delta NEAURC−0,11572 [−0,37456;−0,03539], était insuffisamment rapporté.
Il ne remplace pas le résultat complet de signe opposé (+0,01926).

Autres limites documentées : entraînement log/perte brute non alignés,
extrapolations numériques extrêmes, full-suffix absent, null40/20 contre40/40,
budgets Task B hétérogènes, overhead H2 commun non alloué4,26%.
Pas de nouvelle fuite de cibles ni d'erreur de poids/conditionnement trouvée.
Un contre-exemple avec historique variable valide les partitions à3,33×10⁻¹⁶.

## Preuves et état

RUN : `result/incremental_campaign_20261126T132759Z/`.
L'autorisation, méthodologie, allocations et sources gelées y sont préservées.
H1 complet320 :153 train/51 validation/52 test interne/64 Weather OOD.
H2 complet29/36 :9/9/9/2 sources,11 à dix répétitions, références N2000.
Les7 autres fenêtres restent exclues. Temps historique57 624,883 s,
dépassement24,883 s du plafond16 h : conformité en échec. Aucun nouveau modèle lancé.
Le primaire H1 MASE donne−0,0510 interne et+0,0542 OOD, IC comprenant zéro.
Les29 tables originales et les figures `analysis_v2/` restent inchangées.

AUDIT : `result/bias_audit_20261203/` contient scripts diagnostics, JSON/CSV,
copie des documents avant correction, inventaire de préservation et tests.
Garde ajoutée à `scripts/viz/audit_chronos_incremental.py` : rejeter les alias
de seed CPU32 bits. Zéro collision dans les30 225 objets finalisés; les seeds
et données n'ont pas changé. Le sampler et les modules scientifiques sont intacts.
L'ancien audit complet et son manifeste n'ont pas été relancés/réécrits.
**322 tests offline réussis en237,58 s**, dont deux nouvelles régressions RNG,
dans `AUDIT/pytest.log` et `pytest.json`;62 Markdown/233 liens valides dans
`canonical_links.json`. Les détails et limites figurent dans l'audit.

## Reprise et Git

**Unique suite proposée, non exécutée :** diagnostic offline des préfixes des
pools MC existants, choisis uniquement sur leurs temps/frontières enregistrés.
Plafond proposé2 h de travail/30 min CPU/0 s modèle. Échec si moins de80%
d'appariements dans[0,8;1,25], ou pas de gain RMSE≥10% avec IC de delta MSE
entièrement négatif. Données déjà vues : exploratoire. **Approbation chercheur
après revue requise avant cette tâche.**

Branche `main`, HEAD audité/pré-commit chercheur
`f34ccd4b5f0a34e62f83cdefba928aa1cd11901d`.
Modifications non commitées : garde d'audit, deux tests RNG, documents de
conclusions/navigation/transmission et ordre du handout. Aucun fichier supprimé.
Statut exact, raisons et propositions de staging sélectif dans `AUDIT/GIT_HANDOFF.md`.
Garder données, résultats, checkpoints, copies de provenance et handout hors Git.
Aucun staging/commit/push Codex; prochain SHA inconnu jusqu'au commit chercheur.
