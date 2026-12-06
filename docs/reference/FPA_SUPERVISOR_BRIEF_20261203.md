# FPA / Chronos — note pour la réunion du 7–11 décembre 2026

**Résultat à présenter : nous ne lançons pas le pilote prospectif B1 avec les
partitions actuelles. Le diagnostic mathématique ne justifie pas son coût.**
Le [rapport complet](FPA_DECISIVE_B1_SPRINT.md) conserve les résultats favorables,
les contre-exemples, les formules et les incertitudes.

**Question étudiée.** Peut-on estimer plus précisément, à temps de calcul égal,
la probabilité sous Chronos d'une baisse tardive, en stratifiant les trajectoires
selon les premiers tokens générés ? L'événement E3 porte sur la moyenne des
coordonnées24–31, inférieure au dernier point observé moins0,5 IQR du contexte.
Il s'agit d'une probabilité du modèle sous q50, pas de la justesse des prévisions
ni de leur calibration face au monde réel.

**Ce qui est démontré — observé.** Les29 fenêtres H2 finalisées ont été relues
depuis438 984 chemins numériques sauvegardés, avec leurs tokens, poids et coûts.
La partition P1 n'explique qu'environ **0,14% de la variance de l'indicateur E3**.
Même à nombre de chemins égal, cela représente environ **0,07% de réduction
RMSE idéale**, loin de la cible pratique fixée à10%. Les tirages conditionnels
coûtent davantage dans l'implémentation mesurée. Le ratio RMSE attendu à coût
égal est environ1,11, défavorable; les quatre datasets donnent la même direction.
Les sensibilités optimistes sans setup et avec connaissance gratuite des
variances ne rétablissent pas une opportunité convaincante.

**Le résultat favorable reste visible.** La réalisation historique donnait
RMSE 0.00917 contre.01184 pour MC, soit un ratio 0.775. Ce résultat est reproduit,
mais son intervalle de différence MSE inclut zéro. Weather et Electricity
portent l'essentiel du gain; retirer deux fenêtres influentes donne un ratio 0.918.
Les répétitions, références finies et choix exploratoires permettent des
fluctuations. Cela ne prouve ni une fraude de mesure ni une efficacité réplicable.

**Ce qui reste incertain.** Les groupes résiduels sont grossiers; d'autres
tokens, positions, horizons ou événements pourraient être plus informatifs.
Les coûts futurs pourraient changer. Quatre datasets et29 identités, avec des
canaux possiblement corrélés, ne constituent pas une validation générale.
Deux cas sans aucun événement observé autorisent des queues d'incertitude
favorables; ils ne valident pas un régime utile de sélection.

**Ce que FPA apporte ici.** Une décomposition mesurée de ce que les décisions
de génération changent réellement, et un critère expliquant quand leur exploration
pourrait payer : assez de variance entre branches pour compenser le surcoût.
La stratification et l'allocation de Neyman sont classiques. Aucune nouvelle
méthode supérieure, meilleure précision réelle ou meilleure calibration n'est
établie. Les résultats A/B2/SGA/white-box précédents sont conservés sans nouvelle
campagne : SGA reste une baseline de fiabilité; le white-box établit seulement
une faisabilité locale.

**Conséquence pour Paper1 — recommandation Direction3.** Déprioriser les
partitions B1 actuelles et revenir à la dynamique des trajectoires numériques.
Ne pas ajouter une allocation adaptative avant d'avoir une partition informative.

**Une seule suite proposée, non exécutée :** deux heures d'analyse offline des
chemins H1 existants aux positions0/4/9, zéro seconde de modèle, ≤0,1 Gio.
Figer un contraste de propagation temporelle, exclure le token forcé, et tester
sa réplication entre blocs N20 face au bruit same-token, à q50 et au saut J.
Falsification : aucun effet résiduel répliqué après ces contrôles.
Approbation du chercheur avant ce travail; aucun lancement automatique.

Ce sprint a consommé **zéro seconde d'inférence préentraînée** sur les trois
heures conditionnellement autorisées. **358 tests offline passent.**
