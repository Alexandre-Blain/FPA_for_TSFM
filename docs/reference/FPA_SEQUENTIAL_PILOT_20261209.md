> Mise à jour du 10 décembre : cette proposition a ensuite été autorisée et exécutée dans le [pilote réel](FPA_SEQUENTIAL_REAL_PILOT_20261210.md). Le texte ci-dessous conserve son état et ses plafonds à la livraison initiale.

# Pilote réel proposé après validation hors modèle — non autorisé, non lancé

La mission nocturne ne comprend aucune nouvelle inférence. Ce document est une
proposition de gate unique, pas une commande ni une autorisation. Voir le
[rapport](FPA_SEQUENTIAL_VALIDATION_20261209.md) et les
[définitions mathématiques](FPA_SEQUENTIAL_MATH_20261209.md).

## Une question technique bornée

Mesurer, sur **un contexte existant** Chronos-T5-Mini, la variance extérieure
et le bruit intra-branche d'un contraste naturel D_0:8. Le contexte est le
premier ID éligible dans l'ordre figé de développement ; ce choix ne dépend
pas d'un score ni d'une erreur favorable. Toutes les données historiques sont
déjà révélées : aucune prétention de test prédictif vierge.

Forecast f historique H32 inchangé, dénominateur MASE du contexte positif,
Z=MASE de la trajectoire complète contre f. Politique q50 documentée, T1,
masque valide, top-p1 et ex aequo top-k conservés. Révision locale Chronos-T5-Mini
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b` vérifiée avant tout calcul.

64 unités extérieures indépendantes ; chacune tire deux extensions naturelles
A/B de huit tokens, puis deux blocs indépendants de quatre continuations par
bras. On conserve les contributions signées, les moyennes, variances, graines
et identités de préfixes. Ce n'est pas une intervention greedy ni une nouvelle
mesure de propagation strictement après fork. Le premier pilote emploie des
continuations indépendantes ; le CRN token-par-token exige une validation
spécifique et ne découle pas du couplage inverse-CDF de suffixes énumérés.

Compte brut : 64*(2*8+4*4*24)=**25 600 positions décodées**, soit 128 extensions
et 1 024 continuations. Stocker tokens, valeurs, q sélectionné et p_sel séparés,
seeds, conditionnement complet, échelles et hashes. Pas de logits complets ni
d'activations ; capture des seules probabilités utiles déclarée explicitement.
Checkpoints atomiques par petit lot, arrêt propre et aucune augmentation de R
si la précision est défavorable.

## Budget à faire valider

- Préparation/implémentation et tests hors modèle : **2 heures maximum**.
- Exécution : **45 minutes murales**, dont **30 minutes maximum de processus
  modèle**, sur ce PC uniquement ; zéro coût externe, zéro téléchargement.
- Nouvelles sorties : **64 Mio maximum** ; processus modèle : **12 Gio engagés
  maximum**, avec préflight RAM/pagefile avant lancement.

Le run natif Traffic avait consommé 10 565,843 s pour deux N20/H24 sur862
séries. Un simple prorata de positions donnerait environ5,45min pour25 600,
mais batch, encoder, préfixes et captures diffèrent : **ce n'est pas un benchmark
du pilote et ce temps ne constitue pas un engagement**. Les plafonds proposés
autorisent un arrêt partiel finalisé et un constat d'incompatibilité.

## Critères et résultats négatifs recevables

1. Avant inférence, faux modèles/tests hors ligne : conditionnement sur tous les
   tokens, flux indépendants entre blocs, reprise exacte et marginales q50.
2. Pendant le pilote : arrêt du candidat si ces invariants échouent ; ne pas
   interpréter un score obtenu sous une mauvaise politique.
3. Après : estimer bruit, variance extérieure et précision requise ; ne pas
   annoncer 25% de précision avec64 unités par défaut. Une valeur négative
   ou un signal indétectable ne déclenche pas d'extension automatique.
4. Si les coûts/précisions extrapolés rendent les petits effets impraticables,
   NO-GO pour une campagne de **mesure fine** dans ce régime. Cela ne réfute
   pas l'utilité de features bruitées pour la prédiction du risque réel.

Ce pilote ne compare pas des performances sur de nouvelles séries et ne valide
pas une supériorité FPA. Les cibles MASE, dépassement et perte conjointe
nécessitent ensuite un protocole prospectif distinct et une nouvelle décision.

## Dimensionnement prospectif ultérieur : conditions, pas campagne autorisée

Le nombre de continuations dimensionne la précision de l'estimand sous Q ;
le nombre de sources indépendantes dimensionnera le gain de risque réel.
Le pilote technique d'un contexte ne permet pas de choisir ce second nombre.
Il n'offre ni puissance prédictive ni estimation de dépendance entre canaux.

Un futur protocole devra geler trois cibles : classement de MASE réelle avec
forecast commun ; probabilité de défaillance avec seuil déterminé uniquement
en développement ; événement conjoint défini à l'avance, avec scénarios
naturels et comparateurs à marginales/copules. Prétraitement, calibration et
correction résiduelle E[L−r_passif|features] devront être appris hors évaluation.
Comparer contexte, passifs forts, signal, géométrie, SGA et FPA multi-position
par blocs de features, capacité contrôlée et même fonctionnelle. Aucun nouveau
modèle, backtest ou événement n'a été testé cette nuit.

L'échantillonnage devra grouper les canaux partageant une source physique et
les fenêtres superposées, puis séparer chronologiquement les origines. Avant
collecte, choisir une amélioration minimale pertinente de l'AURC et estimer
sur développement la variance de la différence appariée, avec resampling des
clusters sources et coût des scénarios compté séparément. Le rang global et les
queues lourdes rendent une puissance déduite des seules variances de pertes
ou du nombre de trajectoires injustifiée. Le N prospectif reste donc à chiffrer
après ce travail, sans prétendre que les 176 sources révélées le valident.
Ce programme conditionnel ne remplace pas l'unique recommandation actuelle :
le pilote technique borné, sous autorisation explicite.

## Alternatives et statut du programme

| Famille | Disponible cette nuit | Statut scientifique / travail restant |
|---|---|---|
| Contexte seul |9 features, ridge groupée, aucun futur dans les features | Baseline implémentée ; capacité et dépendance entre canaux restent des limites |
| Passif fort |Risque MC, SD, largeur80%, B passif corrigé, entropie authentique | Comparateur indispensable, déjà fort ; pas une nouveauté |
| Signal des futurs |5 énergies Haar, mêmes trajectoires naturelles | Signal exploratoire ; confirmation et interactions entre bandes non acquises |
| Géométrie |Distances, concentration de covariance, incréments | Implémentée ; intérêt incrémental indéterminé |
| FPA historique |r et B signés full/post, projection vectorielle ; b0 | Ne teste pas toute FPA multi-position ; gain incrémental non établi |
| FPA séquentielle |Exact/synthétique, pick-freeze, produits, ANOVA, couplages | Validité et précision séparées ; profil naturel Chronos non collecté |
| Acquisition hiérarchique |Reconstruction gaussienne, pilote et évaluation frais | Biais local des blocs grossiers déclaré ; transfert Chronos inconnu |
| SGA / MST |Pools natifs fixes, ordre/seuil/poids, comparateurs passifs | Sensibilité algorithmique mesurée ; cause de non-reproduction non identifiée |
| Backtests/résidus |Pas de nouvelles prévisions rolling-origin | Historiques admissibles non collectés dans cette mission ; coût distinct |
| White-box / modèles multiples |Pas de nouvelle sonde ni nouveau modèle | Données et modèles supplémentaires non autorisés |
| Calibration d'événements/joint |Programme défini, pas de nouveau test opportuniste | Seuils et décisions à geler hors futur test ; comparateurs de même fonctionnelle |
| MLMC / Forking Fast continu |Pas de benchmark implémenté | Antériorités à respecter, variance/coût et IC propres à établir |

Les bases statistiques sont connues : martingales, sensibilité conditionnelle,
pick-freeze, ANOVA, produits indépendants, CRN et ondelettes. La contribution
candidate est la caractérisation séquentielle et son utilité empirique. Une
combinaison de features ou un gain contre une SGA faible ne suffit pas à
revendiquer cette contribution.
