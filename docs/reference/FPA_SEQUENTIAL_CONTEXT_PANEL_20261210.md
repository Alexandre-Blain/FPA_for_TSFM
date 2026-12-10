# Extension du pilote naturel D0:8 à trois contextes

<!-- CONTEXT_PANEL_STATE -->
**État : collecte et analyse terminées le 10 décembre 2026.** London reste
scellé et réutilisé ; Electricity et Traffic sont maintenant à 64/64 après une
continuation explicitement autorisée. L'analyse finale est descriptive, hors
modèle, sans nouveau tirage ni comparaison de méthodes prédictives.
<!-- CONTEXT_PANEL_STATE_END -->

Le chercheur demande « test sur un peu plus de contexte pour avoir une meilleur
vue d'ensemble ». L'agent borne cette extension à **deux contextes supplémentaires**,
les deux suivants de l'ordre C_protocol déjà gelé, sans consulter leurs nouveaux
scores. Le nombre deux est un choix de périmètre de l'agent, pas un nombre cité
par le chercheur. Le [premier pilote](FPA_SEQUENTIAL_REAL_PILOT_20261210.md) est
réutilisé, sans nouveau tirage. Cette extension décidée après ce premier résultat
est explicitement distincte d'un panel prospectif choisi avant tout pilote.

Racine neuve : `result/sequential_context_panel_20261210T101322Z/`.
Début conservateur : **10:13:22 UTC**, plafond interne 90 min, fin **11:43:22 UTC**,
réserve de clôture 30 min ; fin de travail modèle **11:13:22 UTC**. L'échéance
initiale des quatre heures, **13:09:47 UTC**, reste également applicable.
Ce bornage ne remet pas à zéro les budgets du pilote.

Après cette exécution initiale partielle, le chercheur a autorisé une
continuation distincte, plafonnée à deux heures supplémentaires. Le dossier
initial est resté inchangé. La continuation a finalisé les 6 paires manquantes
d'Electricity et les 40 de Traffic dans
`result/sequential_context_panel_continuation_recovery_20261210T112534Z/`.
Un premier démarrage a échoué avant tout nouveau tirage à cause d'une empreinte
de portée incompatible ; ses 58,29 secondes sont conservées et imputées au
plafond. Les deux collecteurs ont ensuite terminé à **11:35:19 UTC**. L'analyse
finale des checkpoints atomiques est terminée à **11:48:35 UTC**.

## Panel gelé et question

| Rang dans C_protocol original | Dataset / série | Origine | Statut |
|---:|---|---:|---|
| 0 | London Smart Meters T002788 | 30 896 | Pilote terminé, réutilisé |
| 1 | Electricity Hourly T000091 | 26 144 | Nouvelle collecte fixée |
| 2 | Traffic T000289 | 17 384 | Nouvelle collecte fixée |

Windows : rang0 `dd5734c82ff19a28aeabafcb1074e55b99de5964fe7a5cc1eef49dd15a43f19b` ;
rang1 `edfd93743b1c84d256c99acf5ca95e82fdbfdaaa0c07ba2af3c95a50871e9246` ;
rang2 `8c892985499bde5ea68da0f334954efb45de6f0470d4bf21b76a643945467131`.
Les protocoles enfants filtrent chacun une seule source : leur `selection.order=0`
est local au fichier filtré ; **les rangs originaux 1/2 sont ceux du panel parent**.
Aucun remplacement selon la valeur de D, la précision ou une erreur réelle.

Question technique : avec le même nombre de tirages, la précision et la
décomposition du contraste sont-elles similaires dans ces autres contextes ?
Chaque contexte conserve son forecast H32 historique et son échelle saisonnière
float64 calculée uniquement sur ses 512 valeurs passées. Les échelles sont
respectivement 0,09583189707763236, 129,32172131147541 et 0,03254098364640577 ;
lags 48/24/24. L'échelle tokenizer, distincte, reste fixée au contexte.

**Même protocole par contexte :** Chronos-T5-Mini original, révision
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, q50 valide/T1/top-p1/top-k50 avec
ex aequo, CPU float32/eager/un thread ; préfixes naturels de huit tokens,
R64 paires, deux blocs indépendants × quatre suffixes de 24 tokens par bras.
Cache KV désactivé ; encodeur réutilisé après parité aux tailles de batch réelles.
Décodage sur l'intégralité des tokens précédents. Pas de CRN.

La cible est D0:8=Var(E_q50[Z | huit premiers tokens naturels]), où
Z=mean(abs(Y−f))/a compare la trajectoire modèle au forecast fixé, **pas au
futur observé**. Ce n'est pas une intervention greedy ni une évaluation SGA.
Traffic est ici H32 ; le tableau SGA Traffic/H24 est un autre protocole.

Au gel initial, la grille visait au maximum deux contextes complets :
**128 paires, 256 préfixes, 2 048 suffixes et 51 200 nouvelles positions**,
soit 76 800 positions avec le pilote réutilisé. Après la continuation autorisée,
ces comptes planifiés ont tous été atteints (voir résultats). Les suffixes
conditionnels ne sont pas des paires extérieures indépendantes. Les trois
sources ne forment pas un échantillon aléatoire de datasets et sont
historiques/déjà révélées.

## Budget et invariants

Pour l'exécution initiale, les plafonds gelés en cumul avec le pilote étaient
30 min de processus modèle, 64 Mio de sorties persistantes et 12 Gio engagés par
Job. Le pilote avait consommé 553,6746578 s ; le solde de 1 246,3253422 s était
partagé entre les deux contextes. Un contexte interrompu restait partiel, sans
augmentation de R/n ni reprise automatique. Après l'arrêt partiel, une
continuation distincte a été autorisée avec un plafond supplémentaire de deux
heures ; elle a finalisé les unités manquantes, sans changer le nombre de
paires planifié. L'estimation du pilote, environ 9 min 14 par contexte, n'est
pas un benchmark des deux nouveaux contextes.

Préflight ressources avant chaque admission ; mémoire engagée Job mesurée,
pic de RAM physique non mesuré. Plafond de phase d'exécution 45 min, borné
plus strictement par le solde de processus. CPU local seulement ; zéro
téléchargement, installation, coût externe, nouveau modèle ou Git d'écriture.
Le bilan de stockage final recompte conservativement sorties du pilote,
racine neuve, sources/documents, caches et handout actualisé.

Configuration, entrées, références et flux sont figés avant calcul. Chaque
contexte a un namespace distinct ; vérification des graines complètes **et des
32 bits effectifs** sur les 3 456 flux prévus, pilote compris. Cela évite les
alias connus du sampling CPU et ne constitue pas une preuve d'indépendance
mathématique d'un PRNG. Aucun rééchantillonnage de captures n'est appelé tirage frais.

Les ensembles et paires sont publiés atomiquement. Tokens, valeurs, p_sel non
tronqué, q_sel, entropies q50, paramètres, graines, empreintes et temps conservés.
**Logits complets et activations non conservés.** Une non-conformité de politique
ou de conditionnement arrête le candidat et l'élargissement ; un budget épuisé
donne les unités finalisées disponibles. Aucune exclusion de score défavorable.

## Analyse prévue avant les nouveaux résultats

Comparer par contexte D, SE/RSE descriptifs sur les paires, V8 et son erreur,
composantes signées A/B/C et bruit interne, préfixe + suffixe strict + deux
fois covariance sous le même dénominateur 32a. La moyenne du suffixe sur 24
positions reste une autre cible. Conserver les contributions négatives et
la concentration des écarts quadratiques. ANOVA réutilise les mêmes données ;
son écart au cross-product reçoit un jackknife apparié par paire, descriptif.

Règle pratique fixée avant les nouveaux résultats : D non positif ou RSE >50 %
signale une précision insuffisante de ce contraste à R64/n4. Elle ne sert ni
de test statistique, ni d'arrêt selon score, ni de réfutation de toute FPA.
Les deux contextes prévus restent testés dans les limites de budget.
Ne pas comparer les seuls D comme des scores de risque : les échelles et lois
de perte diffèrent. Aucune moyenne globale représentative, AURC, NEAURC,
supériorité FPA/SGA ou validation d'utilité prédictive n'est déduite de ce panel.

<!-- CONTEXT_PANEL_RESULTS -->
### Résultats effectivement obtenus

L'exécution initiale s'est terminée à **10:42:40 UTC** avec des contextes
partiels. La continuation séparée a ensuite finalisé les unités manquantes ;
les marqueurs de collecte des deux contextes indiquent maintenant `complete`.

| Contexte | Paires finales / 64 | Préfixes naturels | Suffixes conditionnels | Positions | D | SE MC descriptive | RSE | État |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| London Smart Meters T002788 (réutilisé) | 64 | 128 | 1 024 | 25 600 | 0,0216964 | 0,0036554 | 16,85 % | complet |
| Electricity Hourly T000091 | 64 | 128 | 1 024 | 25 600 | 3,1651264 | 0,6573974 | 20,77 % | complet |
| Traffic T000289 | 64 | 128 | 1 024 | 25 600 | 0,0088674 | 0,0026621 | 30,02 % | complet |

Au total : **192 paires extérieures**, 384 préfixes, 3 072 suffixes
conditionnels et 76 800 positions échantillonnées. Les suffixes conditionnels
ne sont pas des unités extérieures indépendantes. Les deux D nouveaux sont
positifs ; leurs RSE descriptives restent sous le seuil pratique préfixé de
50 %. Cela ne fournit pas d'IC calibré et n'est pas un test statistique.
Les estimations intermédiaires calculées sur 58/64 et 24/64 sont conservées
dans les sorties de la première racine ; elles sont remplacées ici par l'analyse
des 64 unités finalisées dans chaque contexte.

Les valeurs D ont les mêmes définitions, mais dépendent de la série, du forecast
et de son échelle MASE ; **ne pas comparer leur amplitude comme un classement
de risque entre séries**.

| Contexte | D préfixe 0:8 | D suffixe strict 8:32 | 2 × covariance | D moyen du suffixe restant* |
|---|---:|---:|---:|---:|
| London | 0,0036930 | 0,0092803 | 0,0087231 | 0,0164984 |
| Electricity | 0,4099365 | 1,3401298 | 1,4150601 | 2,3824531 |
| Traffic | 0,0019014 | 0,0028388 | 0,0041271 | 0,0050468 |

Les trois premières composantes utilisent le même dénominateur 32a et
reconstruisent D ; le terme de covariance est conservé. *La moyenne sur les
24 coordonnées restantes est un estimand distinct. L'ANOVA est une alternative
corrélée sur les mêmes données, pas une validation indépendante.

**Niveaux de conclusion.** **Observed :** D est positif dans les trois
contextes observés et toutes les parités modèle réelles passent. **Suggested :**
les composantes et la précision descriptive varient selon le contexte.
**Hypothesis :** la révélation naturelle D0:8 pourrait apporter une information
sur le risque d'erreur réel ; cette mesure, qui compare les trajectoires au
forecast fixé et non au futur observé, ne la teste pas. **Refuted :** aucune
hypothèse générale n'est réfutée ; l'utilité prédictive n'est ni confirmée ni
testée par ce panel de convenance, révélé après le pilote et limité à trois
sources historiques.
Traffic ici est H32 ; ce n'est pas la reproduction SGA Traffic H24.

### Contrôles, budget et provenance

- `--verify` passe après collecte. Les 3 456 graines des trois contextes sont
  distinctes sur 63 bits et sur les 32 bits effectifs ; aucune indépendance
  mathématique n'est revendiquée.
- La parité modèle réelle passe sur les deux nouveaux contextes : réutilisation
  de l'encodeur, support q50 exact et replay teacher-forced des chemins avec
  tout l'historique, sans cache KV ni tirage de validation.
- L'audit indépendant des sources, forecasts et échelles passe. Les deux
  premières unités de chaque nouveau contexte ont été revues indépendamment :
  décodage, graines, alignement préfixe/suffixe et pertes concordent exactement.
  L'analyse finale a relu les marqueurs/hashes des 192 unités finalisées ; elle
  n'a fait aucun appel modèle ou nouveau tirage.
- Temps modèle cumulé, pilote compris : **2 398,98 s**. La continuation a
  consommé **605,95 s** au total, incluant les 58,29 s du démarrage échoué, sur
  les deux heures supplémentaires autorisées. Le pic Job mesuré est d'environ
  0,95 Gio, sous le plafond de 12 Gio. Aucun téléchargement, installation,
  coût externe, entraînement ou Git write.
- **18 tests ciblés hors ligne passent en 5,83 s** :
  `tests/chronos_fpa/integration/test_sequential_context_panel.py`,
  `tests/chronos_fpa/integration/test_sequential_chronos_pilot.py` et
  `tests/chronos_fpa/unit/test_sequential_pilot_analysis.py`.
- Les **13 tests handout passent en 2,89 s** ; l'audit Markdown couvre
  105 fichiers et 647 liens locaux, sans lien cassé.
- Cette actualisation n'a pas relancé pytest. Le script d'analyse a produit un
  reçu `complete` à 11:48:35 UTC, avec zéro nouvel appel modèle et zéro nouveau
  tirage ; son temps mural n'est pas journalisé par le script.

La racine initiale, ses estimations intermédiaires et ses reçus restent
préservés dans `result/sequential_context_panel_20261210T101322Z/`. Analyse
finale et reçus : `result/sequential_context_panel_continuation_recovery_20261210T112534Z/panel_analysis/`.
Aucune comparaison de méthodes de prévision, AURC/NEAURC, évaluation contre le
futur observé ou inférence de population n'a été faite. Aucun nouveau contexte,
tirage ou benchmark n'est autorisé par cette analyse.
<!-- CONTEXT_PANEL_RESULTS_END -->

## Suivi et provenance

```powershell
$panelRoot = 'result/sequential_context_panel_continuation_recovery_20261210T112534Z'
.\.venv\Scripts\python.exe scripts/runs/run_chronos_sequential_context_panel.py --root $panelRoot --progress
.\.venv\Scripts\python.exe scripts/viz/analyze_chronos_sequential_context_panel.py --root $panelRoot --progress
```

La première commande confirme 64/64 pour les deux collectes ; la seconde confirme
les analyses par contexte finalisées. Le pilote London et les données de la
première racine n'ont pas été modifiés.
Branche main, HEAD pré-commit chercheur au handoff
`90bb1c74af195fc77ec9cc816ee98f23d70b21b0`. Aucun staging, commit ou push par Codex.
STOP après analyse/revue/livraison ; aucune quatrième source automatiquement ajoutée.
