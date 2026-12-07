# Handoff global audité — 7 décembre 2026

Point d'entrée courant pour **tous les changements non commités**, incluant
translation/forme, dimensionnement de puissance et audit autorisé de45min.
Les rapports précédents sont conservés sans réécriture rétroactive.

| Itération | Rapport | Preuves finalisées |
|---|---|---|
| Translation/forme | [Complet](FPA_TRANSLATION_SHAPE_20261207.md) | `result/translation_shape_20261207T102337Z/`, review_v2, review_assets_v3 |
| Puissance connue | [Complet](FPA_SHAPE_POWER_SIZING_20261207.md) | `result/shape_power_sizing_20261207T145628Z/`, six cellules, review, reproduction |
| Audit courant | [Complet](FPA_RESULTS_AUDIT_20261207.md), [note](FPA_RESULTS_AUDIT_BRIEF_20261207.md) | `result/results_audit_20261207T153739Z/`, active_audit.json |

P12 reste indéterminé; réduction brute K9 quantiles/DP meilleure que top-K dans
ce panel. Le dimensionnement connu conserve une niche forte dispersion et
une faible puissance énergétique dans ses deux profils. L'audit confirme un
défaut d'arrondi des distances, corrigé et testé, sans modification des
conclusions à la précision publiée. Les 334 décisions face aux seuils
historiques restent identiques. Les calculs analytiques séparent signal de
population, bruit de centrage appris et incertitude du seuil.

545 tests complets passent. Rejeu source historique :2312 contrôles passent.
Rejeu avec noyau corrigé :31 divergences strictes sur2312, maximum3,4e-10,
conservées explicitement; pas de recalibration intégrale des anciens nuls.
Rejeu puissance corrigé :1152 contrôles passent. Aucune inférence nouvelle,
campagne Monte Carlo supplémentaire, dépendance, opération Git d'écriture.

## Contenu de la livraison globale

Dans la racine de l'audit :

- `GLOBAL_UNPUSHED_HANDOFF.zip` : toutes les sources finales modifiées/nouvelles,
  manifestes SHA256, patch suivi, statuts exacts, raisons/provenance, protocoles,
  CSV analytiques et contrôles, reçus de tests/rejeu et tentatives échouées.
- `GIT_HANDOFF.md`, `pending_files.csv`, `final_status_short.txt`,
  `tracked_source_changes.patch`, `source_delivery/SOURCE_MANIFEST.json` :
  état source vérifiable et propositions sélectives réservées au chercheur.
- `REPRODUCE.md`, `sprint_plan.json`, `attempts/`, `time_ledger.json`,
  `preservation_exit_receipt.json`, `delivery_verification.json`, `complete.json` :
  commandes, plafonds, coûts réels et contrôles de clôture.
- `entry_sources/`, `entry_source_hashes.json`, `previous_chatgpt_handout.zip` :
  sources/ZIP exacts à l'entrée; `historical_entry_inventory.json.gz` :
  inventaire de98977 fichiers anciens, préservation taille/mtime, pas rehash global.
- `saved_result_checks_v3/`, `gaussian_expectations/`, `calibration_risk/`,
  `historical_kernel_replay/`, `translation_seed_replay/`, `power_seed_replay/` :
  preuves actives, incluant la divergence attendue après correction.

`docs/chatgpt-handout.zip` et son `CHATGPT_HANDOUT.md` combiné couvrent les trois
itérations et les704 matrices antérieures, tous les tableaux utiles et les
références nécessaires. Les copies générées sont jetables et ignorées; leurs
sources canoniques font autorité. Les trajectoires, modèles et datasets restent
locaux, hors bundle source. Le précédent handoff global garde sa valeur datée,
mais celui-ci est le point d'entrée courant.

## Git réservé au chercheur

Branche **main**, HEAD pré-commit chercheur
**5612efb6812bdd9ccceeb375cd356e75d828f05e**. Cache local origin/main identique;
aucune vérification distante vivante revendiquée. Entrée :31 chemins sales;
sortie attendue/vérifiée dans les reçus :37 chemins,11 modifications suivies et
26 sources/documents nouveaux, aucune suppression. Les31 hérités sont conservés.
L'audit ajoute un module analytique, un lanceur, un fichier de tests et trois
documents; il corrige aussi le noyau hérité et ses régressions, puis actualise
la navigation, le suivi et l'ordre du handout. Chaque chemin et raison exacts
sont dans `pending_files.csv`/`GIT_HANDOFF.md`.

Aucune écriture Git effectuée; index inchangé. Le nouveau SHA est inconnu
avant commit du chercheur. Les commandes `git add -- <chemins sélectifs>` et
un message proposé figurent dans `GIT_HANDOFF.md`, sans exécution. Ne pas
stager globalement : résultats, raw, modèles, checkpoints, environnements,
ZIP, credentials et matériel privé non publié exigent une revue explicite.
Un commit source ne sauvegarde pas les données scientifiques locales.

**Une seule suite non lancée :** abstract/plan scientifique en30min, coût
zéro modèle/expérience, approbation du chercheur. Falsificateur : argument
nécessitant absence de forme ou validation réelle issue du seul succès
gaussien. Arrêt au gate actuel; aucune prochaine campagne automatique.
