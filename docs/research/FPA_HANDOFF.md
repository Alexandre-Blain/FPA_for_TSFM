# Handoff final — extension bornée du pilote D0:8

10 décembre 2026. La collecte et l'analyse hors modèle du panel sont terminées.
Le [rapport complet](../reference/FPA_SEQUENTIAL_CONTEXT_PANEL_20261210.md)
documente les estimands, décompositions, audits et limites.

## Résultats

London Smart Meters T002788 (réutilisé, 64/64), Electricity Hourly T000091
(58/64) et Traffic T000289 (24/64) : **146 paires extérieures, 2 336 suffixes
conditionnels et 58 400 positions**. Les deux collectes nouvelles se sont
arrêtées normalement au budget, et non à une erreur de protocole ; aucun retry
n'a été lancé. Le D cross-product est respectivement 0,0216964, 3,1476337 et
0,0114007 ; les RSE Monte Carlo descriptives sont 16,85 %, 20,98 % et 42,54 %.
Les échelles/lois diffèrent : ne pas comparer les D comme des scores de risque.
Les composantes du D, les RSE et les calculs ANOVA corrélés sont descriptifs,
sans IC calibré.

**Observed :** D positif dans les trois contextes disponibles ; parité réelle
modèle réussie. **Suggested :** l'hétérogénéité et la précision varient selon
le contexte. **Hypothesis :** D0:8 pourrait apporter de l'information sur
l'erreur réelle ; non testé ici, car Z compare la trajectoire au forecast fixé,
pas au futur observé. **Refuted :** aucune hypothèse générale n'est réfutée ;
l'utilité prédictive n'est ni confirmée ni testée par ce panel historique de
convenance.

## Budget, contrôles et tests

Fin superviseur : 10:42:40 UTC ; durée du panel depuis le départ conservateur :
29 min 18 s. Calcul modèle cumulé avec le pilote : **1 793,03/1 800 s**.
Le dernier reçu conservateur rapporte 27 492 584 octets et le pic Job est
1 068 576 768 octets (plafond 12 Gio). Entrées et forecast provenance revérifiés,
3 456 graines sans alias sur 63 bits ou sur les 32 bits effectifs ; parité
q50/replay du décodeur réussie. Une revue indépendante des deux premières
unités de chaque nouveau contexte passe. L'analyse n'a fait aucun appel modèle
ni nouveau tirage.

Tests exécutés :

- 18 tests panel/pilote/estimateur hors ligne : `5,83 s`.
- 13 tests handout : `2,89 s`.
- Audit des liens Markdown : 105 fichiers, 647 liens locaux, zéro lien cassé.

## Git et préservation

Branche `main`, HEAD pré-commit chercheur
`85aff35900bee25f64de1810ab8e7c1301eaacad`. Aucun staging, commit ou push par
Codex ; le nouveau SHA reste inconnu jusqu'au commit du chercheur. Le worktree
contient aussi des changements antérieurs non commités. Le statut exact, les
chemins de cette itération, les fichiers à garder hors Git et les commandes
sélectives proposées sont dans
`result/sequential_context_panel_20261210T101322Z/GIT_HANDOFF.md`.
Ne jamais ajouter les sorties, captures, checkpoints, caches ou handout/ZIP.

## Prochaine gate

**Recommandation unique, coût 0 :** revue chercheur du rapport et des reçus,
sans nouvelle collecte. Falsificateur : divergence de hash/parité ou désaccord
entre les pertes recalculées depuis les chemins et les reçus indépendants ;
aucune n'est observée dans le périmètre audité. Toute nouvelle source exige une
autorisation explicite et un protocole prospectif distinct. STOP.
