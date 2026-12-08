# SGA / Traffic : note pour le superviseur — 8 décembre 2026

**Nous n'avions pas reproduit les chiffres du papier.** Les quatre tests
antérieurs validaient le graphe sur des exemples synthétiques. Le benchmark
FPA comparait une adaptation SGA sous un protocole communH32/N60.

| Traffic, Chronos-T5-Mini | NEAURC ; hasard=1, plus petit meilleur |
|---|---:|
| Papier, tableau6 |0,706 ±0,045 (écart-type rapporté)|
| Ancienne expérience,16sériesH32 |1,961|
| Nouveau dernierH24, médiane20,861séries |1,695|
| Même procédure, intersection16anciennes |1,855|

Le nouvel essai réduit plusieurs écarts : toutes les séries locales valides,
H24 à la bonne origine, K20, génération native et médiane20 comme le code
auteur. **Le désaccord demeure. Le panel16 ne suffit pas à l'expliquer.**
La moyenne20 donne1,697 ; l'autre intégration1,698. Nous ne retenons donc
pas ces changements comme explication du changement de signe.

Les vérifications indépendantes reproduisent192graphes réels à5,7e−14près.
Le rejeu de3840chemins/122880positions retrouve exactement les entropies et
scores, sans différence de support PAD/EOS.578tests offline passent ; aucun
bug SGA confirmé. Il reste des écarts non résolus : BF16/GPU versus CPUFP32,
lots64/seeds auteur versus lots1, bibliothèques et révisions exactes de
publication. Un contrôle des mêmes16séries donne1,883 en BF16 contre1,855
en FP32 : le seul changement de précision ne rétablit pas le signe testé. Ce nouvel essai est une réplication approchée, pas la reproduction
exacte du tableau. Le bootstrap source NE[1,515;1,854] est conditionnel et
ne traite pas les dépendances physiques entre canaux.

Le résultat FPA antérieur reste valide comme comparaison locale ; il ne
prouve pas une supériorité sur la SGA publiée. Aucun benchmark FPAH32 contre
la nouvelle SGAH24 n'est présenté. La cause exacte du décalage reste ouverte.

[Rapport et preuves](FPA_SGA_PAPER_AUDIT_20261208.md),
[Table6 primaire](https://arxiv.org/pdf/2609.28582v1#page=21),
[handout global](../chatgpt-handout.zip).
Deux heures respectées, historiques conservés, aucune écriture Git.
Une seule suite proposée :60min sur128séries fixes pour isoler lots/graines,
plafond30minmodèle après mesure de faisabilité, nouvelle autorisation requise. Aucune suite lancée.
