# Préparation de la reproduction Chronos-T5-Mini / SGA

**Cadrage initial supersédé :** le chercheur a ensuite fixé 14 datasets,
trois graines et SGA seule, puis approuvé la préparation sans inférence.
La [livraison courante](SGA_PREPARATION_20261208.md) remplace les questions
et recommandations ci-dessous, conservées comme provenance.

8 décembre 2026. **Statut : cadrage demandé, réponses chercheur en attente.**
L'objectif est de reproduire le tableau du papier pour Chronos-T5-Mini et ses
datasets, avec SGA, puis potentiellement FPA. « Kronos Mini » est interprété
provisoirement comme `amazon/chronos-t5-mini` ; confirmation demandée.
Le but complet reste ouvert ; cet inventaire ne constitue pas sa réalisation.

## Éléments observés sans nouvelle inférence

- [Tableau 6 du papier](https://arxiv.org/html/2609.28582v1) : 27 datasets,
  dix méthodes, dont SGA. La légende suit le tableau dans le HTML ; ne pas
  associer au modèle Mini les lignes qui suivent sa légende (modèle Small).
- Dépôt auteur cloné au commit `03d8133912c4e5c813cae084ca5f5358d7e5a206`.
  Les 27 configurations `config/inference/*.yaml` fixent leurs propres horizons,
  entre 4 et 56 ; le contexte configuré et les exclusions doivent être vérifiés
  dans le loader, sans imposer le H32 du protocole FPA historique.
- Configuration auteur : batch 64, deux passes N20, graine 455555,
  bootstrap NEAURC 1000 répétitions / graine 0 si `need_std=True`.
  La prévision ponctuelle utilise la médiane des échantillons ; les pools
  des deux passes ne doivent pas être déclarés indépendants sans contrôle RNG.
- Graphe par défaut : segments 4, seuil DTW 0,25, normalisation seasonal_error,
  alpha 0,1. Ces valeurs ne doivent pas être ajustées pour retrouver le tableau.
- Machine : Intel Core Ultra 7 265U, 12 cœurs physiques/14 logiques,
  16 597 598 208 octets de RAM, GPU Intel exposé par Windows ; aucun NVIDIA
  identifié via Win32_VideoController. Aucun benchmark de débit nouveau effectué.
- Cache Hugging Face : snapshot de `amazon/chronos-t5-mini`
  `bd6a4fde8403b8469acd0abd52852b29dbe61c7b` présent. La présence d'un dossier
  snapshot ne remplace pas une validation complète des fichiers nécessaires.
  Un cache datasets Chronos existe ; la disponibilité exacte des 27 datasets
  et de leurs révisions n'est pas encore établie.
- Aucun des 21 pins du fichier requirements auteur ne correspond à la version
  installée dans `.venv` (paquets absents compris). La liste auteur couvre
  plusieurs familles de modèles ; ceci ne justifie pas d'installer TimesFM ou
  Aurora pour Chronos. Un environnement séparé ciblé demande autorisation.

Inventaire détaillé : `result/sga_sources_20261208/readiness_inventory.json`,
avec les 27 noms/repositories/splits/horizons, versions et snapshots locaux.
Il a été produit par lecture de fichiers et métadonnées de distributions,
sans chargement de modèle, installation ou téléchargement de données/poids.

## Six décisions à obtenir

1. Modèle et périmètre : 27 datasets / colonne SGA, tableau entier avec toutes
   les méthodes, ou autre périmètre explicitement choisi.
2. Plafonds : préparation seule puis chiffrage, ou durée totale/calcul modèle
   autorisés et budget financier éventuel.
3. Calcul local, autre machine GPU fournie, ou cloud avec budget/fournisseur.
4. Autorisation des datasets/poids nécessaires et d'un environnement distinct,
   ou examen préalable de l'inventaire exact des téléchargements/installations.
5. SGA d'abord puis FPA figée sur les mêmes séries et erreurs, préparation
   conjointe avec gate d'exécution, ou SGA seule.
6. Variante FPA : risque/variance interbranches récents, W1/ED post-fork,
   ou comparaison conceptuelle avant choix.

Questions envoyées au chercheur. Les options recommandées ne sont pas des
réponses et aucun plafond ni téléchargement n'est autorisé par leur affichage.

## Limites et prochaine gate

Les écarts Traffic et AustralianElectricity restent ceux des
[rapports antérieurs](SGA_SOURCES_20261208.md). Aucune nouvelle mesure de
performance, parité d'environnement, reproduction de chiffres ou supériorité
FPA établie ici. Les tests précédents restent historiques ; aucun pytest nouveau.
La réussite d'une reproduction sera évaluée selon un protocole figé et des
écarts documentés, sans recherche de graines favorables.

**Une seule recommandation suivante :** après réponses, préparation technique
et estimation de coût plafonnées à 60 min, zéro inférence, avant validation
du budget de campagne. Livrable : périmètre/protocole, disponibilité des données,
dépendances ciblées et plan de calcul vérifiables. Falsificateur de faisabilité :
ressource, dépendance ou coût requis incompatible avec les plafonds choisis ;
dans ce cas proposer un ajustement explicite sans réduire tacitement l'objectif.
Cette étape reste soumise à l'accord du chercheur ; aucune campagne lancée.
