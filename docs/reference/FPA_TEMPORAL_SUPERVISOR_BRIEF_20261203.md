# Réunion du 7–11 décembre : propagation après intervention sur un token

**Décision proposée : Direction3, étude ciblée de dynamique générative.
Sprint terminé; aucune nouvelle inférence n'est autorisée.** Le
[rapport complet](FPA_TEMPORAL_PROPAGATION_SPRINT.md) contient définitions,
tests, contre-exemples, audit de nouveauté et commandes. Le précédent
[NO-GO B1](FPA_DECISIVE_B1_SPRINT.md) reste valable.

## Qu'avons-nous testé ?

À contexte et préfixe glouton fixés, forcer un autre token change-t-il les
**22 valeurs suivantes**, au-delà du saut direct J, d'un décalage persistant
J ou d'une réponse Jφ^k estimée sur le contexte ? Le token forcé est exclu
des distances. Intervention sur la génération du modèle, pas causalité physique.

320 séries originales, cinq jeux,3 840 alternatives aux positions0/4/9 et
386 560 chemins déjà sauvegardés vérifiés. Deux blocs indépendants N20 pour
chaque alternative/référence; **un seul** groupe nul N20 par position.
Sélection sur bloc0, test sur bloc1 : séparation Monte Carlo, pas nouvelle
cohorte prospective.

## Quatre résultats

1. **Observé : certaines différences dépassent les trois lois simples.**
   Pour une alternative sélectionnée par série,107/320 rejettent les trois
   prédictions par distance d'énergie;102 par W1,96 par les deux. Permutations
   de trajectoires entières,19 999 permutations et correction Holm320.
   ED : Londres31/64, électricité33/64, météo9/64, piétons6/32, trafic28/96.
   Cela ne signifie ni qu'un tiers des tokens naturels est conséquent,
   ni que les autres lois sont équivalentes.

2. **Observé : les positifs sont surtout des branches rares et des sauts
   parfois importants.** q50 médian=.00121;94/107 sous1%,106/107 sous5%.
   Probabilité médiane du préfixe glouton et du token conjointement5.8e−7.
   |J|/IQR médian=.728. Les16 positifs au token extrême4095 n'expliquent pas
   tous les résultats. Sensibilité conditionnelle et importance naturelle
   restent distinctes.
   Le protocole H1 incluait délibérément un token numériquement extrême en
   plus de trois alternatives classées par probabilité :101/107 positifs
   viennent de cet extrême, six du classement probabiliste. Les262/58 choix
   primaires correspondants ne représentent pas tous les candidats ordinaires.
   Cette sélection limite fortement la portée du résultat107/320.
   Exception utile : électricité T000292/b0, q50=.0544 et J/IQR=−.1501,
   rejette les trois lois par ED et W1 (p ajusté=.016), avec réponse négative
   amplifiée puis récupération dans les deux blocs. C'est l'unique positif
   primaire à q50≥5%, illustré après les tests, pas une généralisation.

3. **Observé : une partie des effets est précoce; le bruit augmente aussi.**
   Une extension tardive explicitement exploratoire conserve24/320 rejets ED
   sur les pas15–22. Londres T001251 : ED bloc1 de24.365 sur early8 à.00999
   sur late8, contre nul tardif.01425. Une grande distance globale n'implique
   pas une divergence persistante. W1 augmente aussi dans630/960 contrôles
   nuls du bloc1. Un renversement du signe se répète avec intervalles
   ponctuels séparés de zéro, mais reste exploratoire et extrêmement rare;
   aucune phase dynamique ou classification fondamentale établie.

4. **Observé : pas encore de méthode transférable d'identification.**
   Ajouter q50, entropie, probabilité du préfixe et largeur de bin aux
   contrôles J/position/contexte améliore la MSE dans deux jeux exclus sur
   cinq avec IQR, un sur cinq avec écart-type. Les coefficients corrélés ne
   sont pas des lois de population; un modèle linéaire négatif n'établit pas
   l'absence d'information dans les logits.

Les échecs restent visibles : les maxima de découverte météo et piétons ne
passent pas la validation. Une explication simple reste compatible pour météo
T000751 : ED persistante=.140/.170, contre nul=.282/.197 et référence
inchangée=.296/.275 dans les deux blocs. Les contrôles quasi nuls sont
également conservés; compatibilité ne signifie pas égalité démontrée.

## Conséquence pour Paper1

**Suggéré :** C2/C3 peuvent devenir une caractérisation empirique des réponses
numériques, de leur localisation et de leur masse probabiliste. Intervention,
W1, AR(1), renversements et problèmes de bruit étaient déjà connus dans nos
expériences et les travaux FPA/TSFM. Nouveauté possible : caractérisation plus
large et contrôlée, pas nouveau principe ou explication neuronale identifiée.

Rejeter le gain1 et AR(1) n'élimine pas des explications numériques plus
flexibles, la quantification ou la saturation. Aucun gain de prévision,
calibration, allocation ou coût démontré. Direction1 manque d'un sélecteur
validé; Direction2 d'un besoin de représentation démontré. Direction4 serait
prématurée pour la dynamique étroite; le mécanisme pratique B1 reste NO-GO.

## Une seule suite proposée, non exécutée

Contrôle prospectif de branches communes :10 nouveaux IDs, deux par jeu,
choisis sans futurs; b0, alternative non gloutonne de q50 maximal avec
q50≥.05, sans sélection sur ses continuations. Deux blocs N50 indépendants
pour G, A et N,3 000 chemins; même ED/IUT, Holm10, horizon strict22.
Plafonds proposés :30 minutes de processus modèle local,30 minutes offline,
0.1 GiB, sondes et tentatives incluses. Geler avant résultats la règle,
la précision et le critère de continuation : au moins3/10 rejets dans au
moins deux jeux; sinon arrêter cette extension vers les branches communes
sans conclure à l'égalité ni nier les effets rares. **Accord explicite du
chercheur requis. Aucun élément de cette suite n'a été exécuté.**

Sprint présent : **0 seconde d'inférence,0 nouveau chemin**, aucune dépendance
installée;374 tests offline passent. Calculs anciens reproduits avant analyse
nouvelle; données, rapports et travail B1 préexistants préservés.
Main, HEAD avant commit chercheur
`b279a89a577d913573ef6cbe9f4725da7c628ad3`, identique à GitHub lors du contrôle.
Aucun Git write par Codex; nouveau SHA inconnu avant commit du chercheur.
Figures et tables jointes dans `docs/chatgpt-handout.zip`.
