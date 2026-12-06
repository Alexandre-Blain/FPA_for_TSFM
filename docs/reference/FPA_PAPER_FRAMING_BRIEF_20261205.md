# Choix de contribution pour la réunion — 5 décembre 2026

**Recommandation : un papier empirique de mesure et de caractérisation sur
l'information des trajectoires numériques et sa perte lors du regroupement
des branches.** Cette recommandation doit encore être adoptée ou corrigée
par le chercheur. Elle ne constitue pas un résultat confirmé sur tous les
TSFM ni une autorisation d'expérience supplémentaire.

Titre de travail : **Token Forks in Chronos: Numerical Trajectory Information
and Loss under Branch Coarsening**.

Phrase centrale à défendre :

> Sur Chronos-T5-mini, l'effet d'une alternative imposée ne résume pas
> l'information de toute la décision générée. Les comparaisons du support
> complet avec des regroupements, sur les mêmes tirages, montrent ce que
> l'agrégation peut masquer dans les lois de trajectoires numériques.

Le [rapport de revue](FPA_PAPER_FRAMING_REVIEW_20261205.md) fournit la matrice
des revendications, un abstract anglais prêt à discuter, les contributions,
le plan du papier et les sources primaires vérifiées.

| Ce qu'on garde | Ce qui limite la revendication |
| --- | --- |
| Cinq références complètes q50 ; dépendance détectée au-delà de quatre prescriptions numériques | Extension adaptative, cinq contextes réutilisés, un seul checkpoint |
| Sur les mêmes tirages, regroupement greedy/alternative/résidu : rétention estimée d'environ3% en Electricity | Ratios bruités ; valeurs négatives conservées ailleurs ; pas un taux de population |
| Information brute complète :0,26–3,80% de dispersion d'énergie | Ce n'est ni l'information de Shannon ni une réduction d'erreur de prévision |
| Précision favorable pour une cible grossière, cinq contextes/huit répétitions, coût mesuré comparable | Deux intervalles descriptifs incluent l'absence de gain ; aucun résultat d'efficacité full-token |
| Échecs et contrôles conservés : pilote courant0/9, géométrie fragile, H0=MST | Aucune égalité démontrée par non-rejet ; pas de sélecteur général ni mécanisme topologique |

**La nouveauté doit être empirique.** Les décompositions d'énergie, leur lien
aux noyaux et les indices de sensibilité distributionnelle existent déjà.
La revue ajoute notamment [Da Veiga, §3.2.1](https://arxiv.org/pdf/2101.05487)
à cette frontière. Ni une distance nouvelle, ni le simple fait d'intervenir,
ni la pondération des branches ne sont des nouveautés établies ici.
Un article potentiellement proche sur les interventions d'activation reste
inaccessible dans sa source primaire ; aucune revendication de « première
méthode » n'est défendable à ce stade.

Les trois contributions proposées sont : **C1**, une mesure numérique
auditée, avec politique q50, support strictement post-fork, saut J séparé et
blocs indépendants ; **C2**, la quantification empirique de la perte de
résolution et de l'hétérogénéité ; **C3**, une interprétation encadrée par les
propagations numériques simples, les probabilités et le bruit Monte-Carlo.
La précision à coût comparable de la cible grossière reste un résultat
secondaire utile, sans être promue en méthode générale plus efficace.

Pour un contexte fixé, J identifie presque le token : ne pas écrire que nous
avons isolé une information « au-delà de J exact ». Nous testons quatre
prescriptions de propagation, pas toutes les explications numériques possibles.
Le0/9 et le5/5 utilisent des budgets et tests différents : seule la comparaison
coarse/full sur les mêmes tirages soutient directement le résultat de résolution.

Si le superviseur exige une nouvelle méthode avec bénéfice full-token
transférable à coût total égal, **les preuves actuelles ne remplissent pas
cette exigence**. Elles permettent de choisir et rédiger un cadrage empirique
précis ; la nouveauté et la suffisance pour publication restent à examiner.
Le [rapport expérimental](FPA_CENTRAL_CONTRIBUTION_SPRINT.md) et le
[replay des couches](FPA_LAYER_REPLAY_SPRINT.md) restent inchangés.

La revue autorisée de30min est terminée sans appel modèle, nouveau chemin
ou calcul scientifique. Les vérifications de documents, hashes et export
sont de la maintenance ; les408 tests du replay restent un résultat antérieur.
Les11 tests de maintenance de l'export passent en4,71s pendant cette revue.
Aucun superviseur n'a été contacté et aucune décision chercheur n'est inventée.

**Une seule suite proposée, non exécutée :**60min de rédaction de l'introduction
et de la section de mesure, sans modèle ni nouveau calcul scientifique.
Falsificateur : un recouvrement bibliographique primaire ou une généralité
non soutenue ne laisse plus de distinction empirique défendable ; réviser
alors la revendication avant de poursuivre. Gate : adoption ou correction
du cadrage par le chercheur. Aucune nouvelle inférence n'est autorisée.
