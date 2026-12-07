# Handoff global des changements non poussés — 7 décembre 2026

**Les deux dernières itérations sont livrées ensemble : réanalyse
translation/forme et dimensionnement de puissance. Aucune écriture Git,
aucun push.** Branche `main`, HEAD pré-commit chercheur
`5612efb6812bdd9ccceeb375cd356e75d828f05e`. La référence locale `origin/main`
pointe aussi sur ce HEAD; GitHub n'a pas été interrogé en direct pendant cette
suite. Le travail décrit ici reste dans le worktree, sans nouveau commit.
Le prochain SHA est inconnu tant que le chercheur n'a pas committé.

## Lecture et paquets globaux

1. [Réunion puissance/spécialisation](FPA_SHAPE_POWER_BRIEF_20261207.md) et
   [rapport complet](FPA_SHAPE_POWER_SIZING_20261207.md).
2. [Réunion translation/forme](FPA_TRANSLATION_SHAPE_BRIEF_20261207.md) et
   [rapport complet précédent](FPA_TRANSLATION_SHAPE_20261207.md).
3. [Handoff exécutif](../research/FPA_HANDOFF.md),
   [handout combiné](../chatgpt-handout/CHATGPT_HANDOUT.md) et
   [ZIP de revue ChatGPT](../chatgpt-handout.zip).

Racine de livraison globale : `result/shape_power_sizing_20261207T145628Z/`.

| Artefact sous cette racine | Contenu |
| --- | --- |
| `GLOBAL_UNPUSHED_HANDOFF.zip` | Tous les fichiers sources modifiés/nouveaux, manifeste SHA256, patch suivi, statut exact, propositions de staging, protocole/profils/CSV/figure de puissance et copie du handout ChatGPT global |
| `GIT_HANDOFF.md`, `pending_files.csv` | Chaque chemin, raison, hash, taille et provenance : hérité inchangé, hérité mis à jour ou nouveau dans cette suite |
| `tracked_source_changes.patch`, `final_status_short.txt` | Diff suivi contre le HEAD ci-dessus et statut exact des fichiers suivis/non suivis |
| `source_delivery/SOURCE_MANIFEST.json` | Snapshot et hashes des sources de reproduction, incluant les dépendances existantes |
| `power_protocol.json`, `profiles/`, `cells/`, `review/`, `reproduction/` | Grille figée, références/profils, 5352 statistiques simulées, seuils/puissance et contrôles de reproduction |
| `REPRODUCE.md`, `attempts/`, `time_ledger.json` | Commandes, limites, graines, runtimes réels et essais |
| `preservation_exit_receipt.json`, `delivery_verification.json`, `complete.json` | Périmètre exact des audits de préservation, liens, hashes, CRC, tailles et clôture |

Le paquet global est portable pour **examiner les modifications** contre le
HEAD nommé; il ne constitue pas un backup de tous les résultats bruts. Aucun
script automatique de restauration ou de mutation Git n'est fourni. Le ZIP
ChatGPT contient les documents actifs et références utiles, les tableaux des
deux missions et le paquet validé de 704 matrices conditionnelles antérieures,
avec les poids et labels. Les archives documentaires ne deviennent pas des
instructions courantes. Les trajectoires brutes, datasets, checkpoints modèle,
environnements et secrets sont exclus des paquets.

## Ce qui reste empiriquement établi

**Translation/forme, mission précédente.** Sur 12 séries P12, quatre datasets,
q50 complet à b=0, deux N32/token : RMSE du déplacement 0,138 IQR sans
translation, 0,139 avec l'AR du contexte et 0,476 avec la famille flexible
apprise sur R20. Cette dernière améliore pourtant 7/12 séries; l'échec global
vient surtout d'une extrapolation londonienne rare, conservée sans retouche.
Le B recentré/T brut de 1,948 % reste sous les quantiles empiriques complets
2,173/2,235 %. La forme P12 est **indéterminée**, pas absente. La résolution
brute K9 reste observée; les rétentions U top/quantiles/DP sont
21,64/86,45/94,81 %. Les références croisées historiques sont préservées à
estimateur identique. R20 apporte une suggestion rétrospective, pas une
réplication prospective de forme. SGA : 0/37 fenêtres communes, aucun faux join.

**Puissance, suite explicitement autorisée.** Deux premiers profils par ordre
du manifeste, sans nouvelle série ni tirage Chronos. Six cellules N32/64/128,
199 nuls de calibration puis 99 répétitions/scénario, soit 5352 expériences
mathématiques terminées. À N128, le meilleur taux énergétique est 48,48 %
pour London et 24,24 % pour Electricity; toutes les bornes Wilson supérieures
restent sous 80 %. La covariance à marges égales et t5 à mêmes moments restent
difficiles à détecter. En revanche, sous échelle 0,50, la variance atteint
100/96,97 % à N64 et la règle fixe des trois 100/92,93 % : une spécialisation
de dispersion existe sous cette famille connue. Aucun transfert réel n'est établi.

**Limite importante conservée.** London N32 rejette le nul 6/99 fois pour
l'énergie. La validité du rang est inconditionnelle sur la calibration, sans
garantie d'un taux conditionnel de 2,5 % pour chaque seuil réalisé. Les Wilson
conditionnent sur le seuil; les intervalles de quantile nul sont séparés.
Deux profils fixes et un nul gaussien ne donnent ni puissance de panel P12,
ni validité sous les queues réelles. Un rejet momentiel de t5 ne prouve pas
une modification des moments populationnels. Aucun seuil n'est réajusté pour
effacer ces limites, aucun cas favorable n'est substitué au plan.

## Ensemble des modifications locales et séparation des itérations

À l'entrée de la suite, **22 chemins étaient déjà en attente** : dix fichiers
suivis modifiés et douze nouvelles sources/documents de translation/forme.
Leur contenu est copié dans `entry_sources/` avant modification. La suite
ajoute un module de simulation/contrôle de rang, deux scripts de dimensionnement
et revue, deux fichiers de tests, deux rapports de puissance et ce rapport
global. La variante méthodologique datée ajoute une modification suivie du
protocole. La livraison comporte ainsi **31 chemins : onze modifications
suivies, vingt fichiers nouveaux, aucune suppression**. L'index de staging
reste inchangé et vide. La liste exhaustive et les motifs figurent dans
`pending_files.csv` et `GIT_HANDOFF.md`.

Les définitions historiques V/croisées ne sont pas remplacées silencieusement :
les deux nouvelles analyses emploient une variante U explicitement datée,
centres hors bloc et mélanges q exacts. Le noyau de distances existant et les
résultats historiques sont conservés. Les trois corrections du nouveau
développement translation/forme sont décrites dans son journal; aucun défaut
scientifique hérité n'a été confirmé. Cette suite de puissance n'ajoute pas
de défaut scientifique confirmé ni de nouvelle correction aux anciens scores.

Les rapports historiques de réplication, spécialisation nocturne, propagation
et revue méthodologique restent disponibles comme provenance. Les anciennes
recommandations de suite ne sont pas des autorisations permanentes; la suite
de 90 minutes est maintenant accomplie et n'est pas à relancer automatiquement.

## Validation et préservation

Translation/forme : 531 tests offline, 2312 contrôles numériques, 166400 chemins
historiques réutilisés, 24493 expériences mathématiques, 704 matrices exportées.
Puissance : **538 tests offline passent en 194,97 s**, puis sept tests ciblés
d'export secondaire en 7,59 s et treize tests du handout en 4,79 s. Les répétitions
de tests ne sont pas additionnées comme nouvelles observations indépendantes.
Les **1152 contrôles de reproduction** de puissance passent, écart maximal
9,95e-17. Ils régénèrent deux répétitions par cellule/famille, pas toutes les
5352. Les statistiques négatives, contrôles et lois contradictoires sont conservés.

Le nouvel inventaire de préservation couvre 98158 fichiers historiques,
incluant toute la mission translation/forme clôturée. Son audit compare
taille/mtime nanoseconde, pas une nouvelle relecture cryptographique intégrale.
Les 337 sources d'entrée ont des hashes; les modifications documentaires et
de maintenance sont identifiées séparément. Les lecteurs bruts ont validé les
checksums des quatre ensembles effectivement utilisés. Les marqueurs atomiques,
hashes des sources et ZIP, CRC et liens sont vérifiés dans les reçus de clôture.
L'ancien ZIP ChatGPT est copié dans le nouveau dossier avant rafraîchissement.

Début de la suite 14:56:28 UTC, plafond 16:26:28 UTC; aucune pause d'usage dans
cette suite. `time_ledger.json` donne le temps total réel et les coûts. La
mission précédente comptabilisait 7502,24 secondes, après exclusion documentée
de 8571,04 secondes d'inactivité d'usage; ses calculs de fond restaient comptés.
Aucun élargissement de budget n'a autorisé une nouvelle collecte.

## Revue Git et unique prochain gate

Le chercheur examine les diffs et `pending_files.csv`, choisit les fichiers,
puis exécute lui-même le staging sélectif, commit et éventuelle synchronisation.
Les commandes explicites sont proposées dans `GIT_HANDOFF.md`, **non exécutées**.
Ne pas utiliser un staging global : résultats, copies de handout, ZIP, caches,
datasets et checkpoints doivent rester ignorés. Un commit de sources ne
sauvegarde pas les données locales. Message de commit proposé :
`Calibrate post-fork translation and shape; size known-model power offline`.

**Une seule recommandation non lancée :** revue scientifique/rédaction de
45 minutes, zéro modèle et zéro nouvelle expérience, pour cadrer la résolution
numérique avec la forme indéterminée et le régime synthétique de dispersion.
Falsificateur : si l'argument exige de convertir une non-détection en absence,
ou un succès gaussien en validation Chronos, ne pas promouvoir cet argument.
Approbation explicite du chercheur requise. Arrêt après cette livraison.
