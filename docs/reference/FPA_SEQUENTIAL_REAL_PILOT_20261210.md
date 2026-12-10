# Pilote Chronos de révélation naturelle D0:8 — 10 décembre 2026

<!-- REAL_PILOT_STATE -->
**État : pilote terminé, 64/64 paires finalisées et analysées.** Aucun élargissement ni reprise SGA. STOP à la gate de revue scientifique.
<!-- REAL_PILOT_STATE_END -->

Le chercheur autorise « lance t'as 4h de budget pour le pilote ». Départ de
mission **09:09:47 UTC**, plafond **13:09:47 UTC**, réserve de clôture 30 min.
Les quatre heures couvrent préparation, inférence, revue et livraison. Les
dimensions et autres limites de la [proposition](FPA_SEQUENTIAL_PILOT_20261209.md)
sont conservées : 64 unités extérieures, n=4 par bras/bloc, 45 min d'exécution,
30 min de processus modèle, 64 Mio de sorties, 12 Gio engagés au maximum,
local uniquement, zéro téléchargement, installation ou coût externe.
Ce pilote ne reprend aucune campagne SGA ni le panel de 14 datasets.

Racine : `result/sequential_chronos_pilot_20261210T090947Z/`.
Le budget ne se remet pas à zéro lors d'une reprise ou d'une interruption.
Toute extension du nombre de tirages, contexte ou position est exclue.

## Sélection et estimand

Premier contexte éligible dans l'ordre des 176 sources de développement déjà
figé dans C_protocol : **London Smart Meters, T002788**, origine 30 896,
contexte 512, H32. Aucun score n'intervient dans cette sélection.
Fenêtre `dd5734c82ff19a28aeabafcb1074e55b99de5964fe7a5cc1eef49dd15a43f19b`.
Les anciennes données sont révélées : aucun test prédictif vierge.

Forecast historique H32 inchangé, issu des 60 trajectoires communes sauvegardées.
Dénominateur MASE calculé sur le contexte en float64, lag48 :
**0,09583189707763236**. L'échelle du tokenizer est distincte et reste fixée
au contexte ; elle ne doit pas intégrer les tokens futurs.

Pour chaque trajectoire Y, Z=mean(abs(Y−f))/a est une même fonctionnelle sur
tout l'horizon. La cible est D0:8=Var(E_Q[Z|huit premiers tokens naturels]),
sous **q50**, masque de tokens valides, T1, top-k50 avec ex aequo conservés,
top-p1. Ce n'est pas une intervention greedy ni une causalité physique.

128 extensions naturelles de huit tokens, puis deux blocs indépendants de
quatre suffixes par bras : **1 024 continuations**, soit **25 600 positions
nouvellement décodées**. Les replays et contrôles déterministes sont comptés
séparément ; ils ne sont pas de nouveaux tirages. Il n'y a pas de CRN.

## Mesure et capture

Chronos-T5-Mini original, révision
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, CPU float32, attention eager,
un thread Torch. Chaque appel décode start + **tout** le préfixe précédent ;
le cache KV est désactivé. L'encodeur ne sera réutilisé qu'après parité de
politique sur les tailles de batch réellement employées, 2 et 16.

Les flux sont dérivés de SHA256(master, namespace, unité, étape, bloc, bras,
trajectoire), avec 1 152 graines distinctes. Les blocs partagent seulement le
préfixe prévu ; aucun flux de suffixe n'est réutilisé comme tirage frais.
Les doublons naturels de préfixes ou trajectoires ne sont pas dédupliqués.

Chaque ensemble conserve tokens complets, valeurs, p_sel non tronqué sur
tokens valides, q_sel, seuil top50, masse et entropie q50, graines, empreintes
RNG, paramètres et durées. **Logits complets et activations non conservés.**
Les tableaux de probabilité ne couvrent que les tokens nouvellement tirés ;
les probabilités des huit tokens partagés restent dans l'ensemble préfixe.

Un préfixe et un ensemble de suffixes sont publiés atomiquement, puis une
unité extérieure complète est finalisée dans son propre répertoire. L'analyse
lit uniquement ces unités finalisées. Les données partielles sont préservées
mais exclues. Reprise sans remplacement des ensembles ou unités finalisés.

## Diagnostics préspécifiés

Avec d_b=mean(Z_A,b)−mean(Z_B,b), h=d0*d1/2 estime D. Les 64 paires, et non
les 1 024 suffixes conditionnels, dimensionnent l'incertitude de ce contraste.
La SE empirique est descriptive, sans IC normal déclaré calibré.

v_b=(s²_A,b+s²_B,b)/4 donne l'estimateur de bruit conditionnel
N=(v0*d1²+v1*d0²−v0*v1)/4. Moyenne(N) et S²(h)−moyenne(N) séparent bruit
intra-branche et variation extérieure ; les composantes signées ne sont pas
tronquées. Le dimensionnement en n et R reste plug-in exploratoire ; il est
omis si D ou les composantes nécessaires sont non positifs/négatifs.

Les pertes du préfixe 0:8 et du suffixe 8:32 emploient toutes deux le
dénominateur **32a** : D_full=D_prefix+D_suffix+2 covariance. La moyenne sur
24 positions restantes constitue une autre cible, exportée séparément.
L'ANOVA sur les mêmes données est une alternative corrélée, pas une validation
indépendante. Pas d'AURC/NEAURC ni de gain de risque réel déduit d'un contexte.

## Tests, revue et limites

<!-- REAL_PILOT_RESULTS -->
**Observed — collecte complète.** 64 paires, 128 préfixes naturels et
1 024 continuations conditionnelles ; **25 600 nouvelles positions**. Un seul
processus modèle, sans interruption. Le compteur de forwards et les temps
distincts figurent dans `collection_complete.json` et `attempts/`.

| Diagnostic | Valeur |
|---|---:|
| D0:8, cross-product | 0.021696397 |
| SE Monte Carlo descriptive | 0.0036553772 |
| SE / D descriptive | 16.847853 % |
| Variance des contributions h | 0.00085515406 |
| Bruit conditionnel moyen N | 0.00014615593 |
| SE descriptive de moyenne N | 8.2386038e-05 |
| Variation extérieure C, signée | 0.00070899813 |
| Coefficient B, signé | 0.00057541832 |
| Coefficient A | 3.6821602e-05 |
| Fraction bruit / variance, signée | 0.17091181 |
| Fraction de contributions négatives | 0.109375 |
| V8, variance conditionnelle de perte | 0.010480766 |
| D + V8 | 0.032177163 |
| D ANOVA, mêmes données | 0.02750175 |

D et V8 sont en unités de perte au carré : la perte compare une trajectoire
du modèle au forecast fixé, **pas au futur réel**. Les unités indépendantes du
cross-product sont les 64 paires ; les 1 024 suffixes ne sont pas 1 024 paires.
Le RSE observé n'est ni un test ni une garantie de couverture. ANOVA réutilise
les observations et ne constitue pas une confirmation indépendante.

Décomposition sur le même dénominateur 32a : D_préfixe =
**0.0036930222**, D_suffixe strict = **0.0092803227**,
2 covariance = **0.0087230525**.
Résidu maximal de l’identité par paire : 1.0408341e-16.
La moyenne sur les 24 positions restantes produit séparément
D = 0.016498351 ; elle change la cible.
Le terme de covariance ne doit pas être omis.

**Dimensionnement exploratoire** — la reconstruction A/n²+B/n+C a un résidu
0. C'est une identité algébrique
de la construction, pas une validation des composantes ni de l'extrapolation.
Leurs incertitudes conjointes et celle du dénominateur D sont absentes du tableau.

| n par bras/bloc | R pour SE relative 25 % | R pour 50 % | positions par paire |
|---:|---:|---:|---:|
| 1 | 45 | 12 | 112 |
| 4 | 30 | 8 | 400 |
| 16 | 26 | 7 | 1552 |
| 32 | 25 | 7 | 3088 |

Ces nombres sont des projections plug-in, pas des garanties. Aucun n autre que 4 n’a été exécuté. Le coût 16+96n compte des positions et ne certifie ni temps mural, ni batching, ni allocation optimale.

**Contrôles réels.** Politique de réutilisation encodeur contrôlée aux couples
(batch, préfixe) (2,0), (2,7), (16,8), (16,31) : supports exactement identiques,
probabilités dans atol 1e-6 / rtol 1e-4. Replay teacher-forced de 16 trajectoires
de la première paire, soit 512 positions : écart q_sel maximal 3,91331e-7,
compte de support identique. Ce replay ne couvre pas toutes les trajectoires,
ni une reconstruction indépendante de toutes leurs entropies. Les logits
complets ne sont pas disponibles. L'échelle tokenizer effective est
**0,22400976717472076**, issue de la réduction Torch float32 ; le dénominateur
MASE float64 reste **0,09583189707763236**.

L'analyse a revérifié les hashes de toutes les unités/ensembles et recalculé
Z, préfixe et suffixe depuis les trajectoires brutes : égalité exacte avec les
pertes sauvegardées. Une revue indépendante des deux premières unités confirme
également décodage et pertes exactement ; une seconde revue des 24 premières
confirme graines, préfixes et probabilités sélectionnées à l'arrondi près.
La revue mathématique séparée ne relève pas d'erreur algébrique sous les
indépendances du protocole. Reçus sous `audit_independent/`.

La revue numérique indépendante finale couvre ensuite **64 unités / 128
ensembles** : décodage, Z/J/S et D/SE/N/A/B/C retrouvés exactement ; 1 152
graines et états RNG initiaux distincts, 128 préfixes naturels distincts.
Le maximum de |q_sel − p_sel/masse_top50| est 2,42e-8, compatible avec les
arrondis float32 documentés. Les cinq plus grandes contributions représentent
35,48 % de la somme signée et 57,63 % des écarts quadratiques : la précision
empirique peut rester sensible aux préfixes rares. Aucune contribution exclue.

L'écart ANOVA − cross-product vaut **0,00580535**. Un jackknife déterministe
supprimant une paire extérieure à la fois donne une SE descriptive appariée
de **0,00347337**, en conservant la covariance des estimateurs. Il ne valide
pas une calibration ni une différence de population ; aucun estimateur n'est
choisi pour son résultat. Reçu final :
[audit indépendant](../../result/sequential_chronos_pilot_20261210T090947Z/audit_independent/final_numeric_review.json).

**Tests réellement exécutés, hors modèle.** Suite générale : **658 pass,
6 skip**, 105,928 s ; 22 ciblés finaux : **22 pass**, 50,790 s ; handout :
**13 pass**, 3,37 s. Ces ensembles se recouvrent, ils ne s'additionnent pas.
La suite générale précède les derniers gardes de métadonnées ; les ciblés
finaux couvrent les sources gelées actuelles. La reprise après interruption
est testée avec faux modèle : mêmes hashes bruts et unités finalisées intactes.
Le run réel n'a pas nécessité de reprise. Deux avertissements de retry de
répertoire Windows pendant la suite générale, sans échec.

**Ressources mesurées.** Détails exacts de processus/commit mémoire dans
`attempts/` ; coût de tous les modèles/parités inclus, pas seulement les draws.
Processus supervisé : **553,675 s (9 min 13,675 s)** ; forwards modèle
**528,197 s**, 2 057 appels décodeur et 5 encodeur, parités incluses.
Pic de mémoire Job : **1 068 191 744 octets (0,995 Gio)**, plafond 12 Gio.
Le pic de mémoire Job est une mesure de mémoire engagée Windows, pas un pic de
RAM physique. Le bilan global final, l'occupation conservatrice des sorties
et les empreintes sont dans `delivery_manifest.json`. Les fichiers préexistants
et runs scellés n'ont pas été réécrits.

**Suggested.** Ce contexte permet une mesure technique du contraste naturel ;
la pertinence prédictive et la stabilité entre contextes restent à établir.
**Hypothesis.** Une telle révélation pourrait apporter une feature de risque
complémentaire ; ce pilote ne teste pas cette hypothèse.
**Non établi :** supériorité FPA/SGA, AURC, causalité physique ou validation
d'un profil multi-position. Aucune de ces hypothèses n'est réfutée par ce pilote.

Le bruit interne représente environ **17,1 %** de la variance estimée de h ;
la variation entre préfixes/paires en représente le reste, sous l'incertitude
des composantes. Passer de n4 à n32 ne ferait passer le RSE plug-in à R64 que
de 16,85 % à 15,53 %. **Suggested :** sur ce contexte, multiplier les suffixes
semble moins prometteur que mieux caractériser la variation extérieure.
Cela ne valide pas n1 ni une allocation optimale. Le ratio D/(D+V8), environ
67,4 %, décrit une fraction de variance interne estimée ; ce n'est pas une
fraction d'erreur réelle expliquée et son intervalle n'a pas été calibré.

![Diagnostics du pilote](../../result/sequential_chronos_pilot_20261210T090947Z/figures/pilot_diagnostics.png)

Artefacts : [résumé chiffré](../../result/sequential_chronos_pilot_20261210T090947Z/analysis/summary.json),
[contributions par paire](../../result/sequential_chronos_pilot_20261210T090947Z/analysis/per_outer_pair.csv),
[dimensionnement](../../result/sequential_chronos_pilot_20261210T090947Z/analysis/precision_sizing.csv),
[audit des probabilités](../../result/sequential_chronos_pilot_20261210T090947Z/analysis/probability_audit.csv),
[handoff Git exact](../../result/sequential_chronos_pilot_20261210T090947Z/GIT_HANDOFF.md).
<!-- REAL_PILOT_RESULTS_END -->

Toutes les contributions signées sont conservées : 7/64 contributions h et
5/64 estimations de bruit sont négatives. Aucun filtre de performance,
augmentation de R/n ou modification de paramètres après résultat.

## Une seule prochaine recommandation, non autorisée

Tester la portabilité technique sur **le contexte suivant de l'ordre gelé** :
Electricity Hourly, T000091, fenêtre
`edfd93743b1c84d256c99acf5ca95e82fdbfdaaa0c07ba2af3c95a50871e9246`,
si les vérifications d'éligibilité existantes passent ; même H32/t8/R64/n4,
nouveaux flux distincts figés avant collecte. Plafond proposé : **90 min totales,
45 min d'exécution dont 30 min de processus modèle, 64 Mio, 12 Gio**, local,
zéro téléchargement. Le temps de 9 min 14 observé ici ne garantit pas celui
du second contexte. Falsificateur pratique de l'hypothèse « R64/n4 suffit à
une mesure transférable » : D non positif ou RSE descriptif >50 % sur ce
second contexte ; toute non-conformité bloque le protocole. Ce seuil est une
future règle d'audit, pas un test statistique. **Validation explicite du
chercheur requise avant tout lancement.** Aucune étape suivante exécutée.

## Commandes reproductibles

```powershell
$pilotRoot = 'result/sequential_chronos_pilot_20261210T090947Z'
.\.venv\Scripts\python.exe scripts/viz/progress_chronos_sequential_pilot.py --root $pilotRoot
.\.venv\Scripts\python.exe scripts/viz/progress_chronos_sequential_pilot.py --root $pilotRoot --watch
.\.venv\Scripts\python.exe scripts/runs/run_chronos_sequential_pilot.py --root $pilotRoot --verify
```

Commandes effectivement exécutées pour la collecte et l'analyse :

```powershell
.\.venv\Scripts\python.exe scripts/runs/run_chronos_sequential_pilot.py --root $pilotRoot --execute
.\.venv\Scripts\python.exe scripts/viz/analyze_chronos_sequential_pilot.py --root $pilotRoot
.\.venv\Scripts\python.exe scripts/viz/plot_chronos_sequential_pilot.py --root $pilotRoot
```

Ces trois commandes sont un reçu reproductible du workflow, **pas à relancer
dans la racine finalisée** : elles refusent de remplacer une collecte, une
analyse ou des figures terminées. Initialisation et préparation précèdent
le gel ; les arguments/configuration et snapshots figurent dans `mission.json`,
`config_at_start.json` et `source_at_collection/`. La commande enfant exacte,
ses variables hors ligne et son budget sont dans `attempts/` et le superviseur.
La disponibilité du code n'autorise aucune relance après la livraison.
Branche initiale `main`, HEAD pré-commit chercheur
`85aff35900bee25f64de1810ab8e7c1301eaacad`. Aucun Git d'écriture par Codex.
