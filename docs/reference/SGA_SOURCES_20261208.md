# Reprise du projet et récupération SGA — 8 décembre 2026

La demande porte sur la reprise du contexte du projet et, en premier lieu,
la récupération du dépôt et du papier SGA. Le chercheur a explicitement
autorisé une exception limitée à `git clone` du dépôt externe dans un dossier
ignoré. Cette exception ne modifie pas la propriété de Git dans FPA_for_TSFM.

## Sources récupérées et vérifiées

- [Dépôt auteur](https://github.com/zhangsq-nju/SGA), cloné intégralement dans
  `result/sga_sources_20261208/SGA/` : deux commits, branche main, HEAD
  `03d8133912c4e5c813cae084ca5f5358d7e5a206`, worktree du clone propre.
  Ce HEAD correspond à la référence déjà utilisée par le projet.
- [Papier v1](https://arxiv.org/abs/2609.28582v1), Hu et al.,
  *SGA: Uncertainty Quantification for Multi-Step Forecasting in Time Series
  Foundation Models*, récupéré dans
  `result/sga_sources_20261208/SGA_2609.28582v1.pdf` (9 154 906 octets).
- `result/sga_sources_20261208/manifest.json` conserve URLs, révision, date UTC,
  tailles et SHA256 des 67 fichiers de sources et du PDF.
  `verification.json` confirme les 68 empreintes/tailles, signature et fin PDF,
  propreté du clone et correspondance du commit historique.

Téléchargement PDF et calcul des empreintes : 2,039 s selon le manifeste ;
ce temps ne représente pas la durée totale de relecture et de livraison.
Aucun environnement installé, téléchargement de données/poids ou lancement
de modèle. Aucun pytest exécuté pour cette récupération documentaire ;
la vérification des artefacts est distincte des tests scientifiques historiques.

## Contexte repris

Lecture de l'index, des guides du projet, du north star, du statut, des décisions,
du protocole, du workflow, de la tâche courante et des derniers rapports SGA ;
inspection du port local et des fichiers/configurations originaux récupérés.
Le projet actif étudie les interventions sur des tokens de sortie Chronos-T5
et les distributions numériques conditionnelles. SGA construit un graphe
de segments de trajectoires échantillonnées pour scorer l'incertitude ;
sa comparaison avec FPA demande de distinguer protocole local et benchmark auteur.

**Observed, d'après les rapports existants, sans nouveau calcul :** les contrôles
de code/rejeu concordent, mais Traffic donne NEAURC 1,695276 contre 0,706 publié.
AustralianElectricity donne 1,476309 pour la graine primaire contre 1,180 publié ;
le critère de proximité fixé avant résultats échoue. Les graines secondaires
restent des sensibilités, sans sélection de la meilleure.
[Audit Traffic](FPA_SGA_PAPER_AUDIT_20261208.md) et
[validation complète](FPA_SGA_VALIDATION_20261208.md) restent les sources
scientifiques. La récupération présente ne résout pas leurs écarts.

**Hypothesis :** une sélection de résultats par les auteurs reste non démontrée.
Aucune nouvelle conclusion de supériorité FPA n'est acquise.

## Livraison et gate

Branche FPA `main`, HEAD avant commit chercheur
`8021b88436cd52c0e8fbeb2ed004adf6ca01ad48`, arbre propre à l'entrée.
Modifications documentaires : ce rapport, FPA_STATUS, FPA_DECISIONS et
FPA_HANDOFF ; le précédent handoff est conservé dans
`result/sga_sources_20261208/previous_FPA_HANDOFF.md`.
Clone, PDF, manifestes, sauvegarde du handoff et copies générées restent ignorés.
Le nouvel SHA est inconnu jusqu'au commit du chercheur. Aucun index, commit
ou remote du projet FPA modifié.

**Une seule recommandation suivante, non lancée :** revue statique ciblée
papier/code/protocole local, 30 min, zéro inférence, avec tableau des différences
encore susceptibles d'expliquer Traffic. Falsificateur d'une piste : le paramètre
ou chemin incriminé est déjà identique dans les sources et manifestes disponibles.
Nouvelle approbation explicite requise ; arrêt après cette récupération.
