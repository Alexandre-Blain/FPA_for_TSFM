# Réunion superviseur — contribution candidate, 4 décembre 2026

**Direction suggérée : mesurer l'information numérique d'une décision générée et ce que l'agrégation des branches fait perdre.** Les expériences sont terminées ; arrêt pour revue chercheur. [Rapport complet](FPA_CENTRAL_CONTRIBUTION_SPRINT.md), [figure principale](../../result/contribution_sprint_20261204/figures_v2/full_token_resolution.png).

> Sur Chronos-T5-mini, la dépendance des trajectoires peut être répartie entre de nombreux tokens. Tester une seule alternative probable ou un résidu agrégé ne mesure pas toute l'information de la décision. Il faut contrôler les probabilités, la résolution des branches et le bruit Monte-Carlo.

C'est une **contribution empirique et de mesure candidate**, pas encore une conclusion générale sur les TSFM. Les décompositions d'énergie, noyaux et tests utilisés sont connus. Aucun gain de prévision, de calibration ou nouveau mécanisme neuronal n'est établi.

## Quatre résultats à présenter

1. **Le support complet révèle une dépendance manquée par les résumés.** Sur cinq contextes fixés avant cette extension, chaque token q50 positif reçoit deux blocs indépendants N32 :50 tokens et 3 200 chemins par contexte. Les cinq rejettent les quatre prescriptions numériques après Holm5 : trajectoires inchangées, saut persistant, AR1 du contexte et impulsion AR(p). L'information brute représente seulement0,26–3,80% de la dispersion d'énergie : significative ne veut pas dire dominante. Cette extension est adaptative et explicitement tracée.

2. **L'agrégation n'est pas neutre.** Sur les mêmes chemins exhaustifs, la partition greedy / alternative la plus probable / résidu conserve environ 36% de l'information à Londres,3% en Electricity,63% en Weather ; les estimations Pedestrian/Traffic restent proches de zéro et négatives par bruit Monte-Carlo. Le résidu contient pourtant une dépendance détectable dans les cinq cas. Dans les320 contextes historiques,2,284% est une estimation de borne inférieure, pas de l'importance totale du premier token. Les courbes de résolution sont descriptives et ne démontrent aucun coût de collecte réduite.

3. **Une utilité de mesure est prometteuse, mais porte sur une cible grossière.** Cinq contextes, huit répétitions de vrais nouveaux tirages par méthode, 192 chemins par répétition. FPA estime la même information à trois groupes que le Monte-Carlo naturel poststratifié. Ratios de variance FPA/MC : .052/.221/.673/.062/.059 ; ratios de coût mesurés .923–.999. Les intervalles descriptifs incluent encore l'absence de gain pour Electricity et Weather. Les comparateurs avec pilote indépendant, coût compris, sont conservés. Ce résultat ne démontre pas l'efficacité pour l'information des50 tokens.

4. **Pas de résultat universel sur les alternatives courantes.** Le pilote prospectif trouve0/9 rejets après la correction prévue sur 10 places ; une place Pedestrian reste manquante. Son seuil de continuation échoue : aucune extension de ce bras. L'ancien corpus fournit quatre exceptions parmi278 sources ayant un candidat éligible. Les quatre cas historiques fixés sont rééchantillonnés : tous rejettent les quatre prescriptions, y compris le cas Weather précédemment non rejeté à N20. Une ancienne non-significativité ne démontrait donc pas l'égalité. Le renversement rare reste incertain dans son bloc de validation tardif ; pas de « transition de phase » démontrée.

## Ce qu'on peut défendre

Le papier peut distinguer **impact conditionnel d'une branche**, **information de toute la décision pondérée par q50**, et **information perdue par le regroupement**. Cette distinction change l'interprétation de résultats positifs comme négatifs. Pour un contexte fixé, le saut J identifie presque le token : on ne prétend pas découvrir une information supplémentaire après conditionnement exact sur J. On rejette quatre prescriptions précises, pas toutes les explications numériques possibles.

La nouveauté ne peut pas être « appliquer une distance connue » ou « intervenir sur un TSFM ». Elle doit venir de la question opérationnelle, des contrôles et de la caractérisation mesurée. Un modèle mini, cinq références complètes et huit répétitions ne suffisent pas à une affirmation générale. Le NO-GO B1 sur l'estimation d'événements reste inchangé. Le risque de recouvrement bibliographique est documenté ; aucune revendication de première méthode.

## Travail réellement effectué

43 360 nouveaux chemins dans958 ensembles,33 requêtes déterministes de contexte ; neuf nouvelles séries et quatre anciennes séries rééchantillonnées. Les cinq contextes des mesures de précision et de support complet sont réutilisés, pas dix nouvelles séries indépendantes. CPU local, checkpoint figé,26,04 min cumulées de processus modèle ; environ30 min offline, échecs compris. **392 tests offline passent**. Données, rapports antérieurs, identifiants, préfixes et tirages sont audités ; les copies d'upload sont jetables. Le Git est réservé au chercheur.

## Une seule suite proposée — non exécutée

Valider la mesure **du support complet à coût comparable sur 12 séries inédites**, trois par dataset disponible hors Pedestrian, sélectionnées sur contexte uniquement, sans seuil q>=.05. Tous les tokens q50 :2xN32 ; naturel : même nombre de chemins. Huit partitions disjointes de vrais tirages donnent les répétitions, sans bootstrap présenté comme nouvelle inférence. Contrôles naturels HT/poststratifiés et résolution à90% de masse fixés avant résultats. Plafonds :90 min modèle local,45 min offline,0,2 GiB. Si moins de8/12 sources montrent au moins20% de réduction de variance à coût comparable, ou si les contrôles d'estimation échouent, ne pas promouvoir une contribution d'efficacité. **Approbation chercheur requise avant lancement.**
