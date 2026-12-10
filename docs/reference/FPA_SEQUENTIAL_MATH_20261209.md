# Validation séquentielle hors modèle : définitions et contrôles

Mission autorisée par `FPA_prompt_codex_nuit_validation_complet.md`, sections
0–7 ; l'annexe de lecture seule est supersédée pour cette mission seulement.
Le [rapport expérimental](FPA_SEQUENTIAL_VALIDATION_20261209.md) distingue
validation mathématique, précision synthétique et utilité exploratoire réelle.

## Objet commun

Contexte, forecast et politique Q fixés. Pour un résultat scalaire Z fixé sur
tout l'horizon, F_t est la filtration des **préfixes naturels** :

```
M_t = E[Z | F_t]
V_t = E Var(Z | F_t)
D_s:t = V_s - V_t = E[(M_t-M_s)^2], s < t.
```

La dernière égalité vient de l'orthogonalité des différences de martingale :
E[(Z-M_s)^2] = E[(Z-M_t)^2] + E[(M_t-M_s)^2]. Il faut Z dans L2.
Les mêmes identités valent pour un plongement hilbertien carré intégrable.
Les incréments se somment, mais une estimation finie peut être négative.
Un préfixe greedy fixe et une cible dont le suffixe change ne sont pas cet objet.

## Estimateurs effectivement implémentés

- Pick-freeze : préfixe naturel à t, deux suffixes conditionnellement iid ;
  E[(Z1-Z2)^2/2] = V_t. Les différences V_s−V_t utilisent des collections
  indépendantes dans le contrôle actuel. Deux suffixes à innovations identiques
  produiraient un faux zéro et constituent un contrôle négatif testé.
- Cross-product : U à s ; extensions A/B iid jusqu'à t ; deux réplications
  indépendantes conditionnellement à U,A,B ; d_r est la différence des moyennes
  de n continuations des deux bras. E[d1*d2/2 | U,A,B] = delta²/2. En intégrant
  A/B puis U, on retrouve D_s:t. Ne pas exclure A=B.
- Si Var(d_r | U,A,B)=v, alors Var(d1*d2/2 | U,A,B)
  = (v²+2v*delta²)/4. La variance totale ajoute Var(delta²/2), qui ne disparaît
  pas en augmentant n. Les conditions de moments concernent aussi cette
  moyenne extérieure ; pas de garantie générale obtenue du seul L2 marginal.
- Distributionnel : pour rho(a,b)=||phi(a)-phi(b)||², le contraste
  [rho(A1,B2)+rho(B1,A2)−rho(A1,A2)−rho(B1,B2)]/4 estime D hilbertien.
  Le programme emploie la distance euclidienne, de type négatif. Le B énergétique
  historique vaut 2D ; le RMS historique ajoute la division par sqrt(H).
- CRN : mêmes uniformes uniquement entre A et B **dans un bloc**, inverse-CDF
  dans un ordre de feuilles fixé ; deux blocs indépendants. Les marginales sont
  exactes. v = (sigma_A²+sigma_B²−2Cov)/n ; Cov peut être négative. Ce couplage
  n'est pas appliqué au pick-freeze ordinaire et ne représente pas une causalité
  physique.

Les tests énumèrent les feuilles et les quatre continuations, indépendamment
de la simulation. Les moments conditionnels sont également reconstruits par
intersection exacte des intervalles CDF pour CRN. Les variances des branches
HT et dense sont calculées par formes quadratiques, puis comparées aux
réplications indépendantes ; elles ne sont pas supposées exactes pour un
plug-in avec allocation adaptative réutilisant ses observations.

## ANOVA : formule finie vérifiée indépendamment

K scénarios iid, n réplications conditionnellement iid, tau=M−EM,
B=E tau², v=EV, V=Var(Z|scénario). L'estimateur est la variance empirique
des moyennes de scénarios moins la moyenne des variances intra/n :

```
Var(Bhat) = [Var(tau²)+4 E(tau² V)/n+2 E(V²)/(n(n−1))]/K
            + 2(B+v/n)²/[K(K−1)].
```

Preuve reconstruite : poser A=tau+epsilon_bar et
q=tau²+2tau*epsilon_bar+sum(i!=j)epsilon_i*epsilon_j/[n(n−1)]. Alors
E[q|scénario]=tau² et Var(q|scénario)=4tau²V/n+2V²/[n(n−1)]. Les termes
linéaires et les produits ont covariance nulle par centrage et indices
distincts, sans hypothèse de symétrie. Bhat est la moyenne des q moins la
U-statistique extérieure de noyau A_k*A_l. Leur covariance est nulle car
EA=0 ; la variance de cette dernière vaut 2(EA²)²/[K(K−1)].

Contrôle indépendant : calculer Bhat=x'Ax ; énumérer toutes les erreurs
Rademacher et intégrer les moments quadratiques des moyennes gaussiennes.
K3/n2/B1 donne 2+5/12, contre 2+13/36 dans Eq10 de Sun et al. La correction
est finie et ne réfute pas l'optimum asymptotique à coût extérieur nul.
[Article](https://users.iems.northwestern.edu/~apley/papers/2011%2C%20Efficient%20Nested%20Simulation.pdf),
[supplément](https://pubsonline.informs.org/doi/suppl/10.1287/opre.1110.0932/suppl_file/opre.1110.0932-sm-ec.pdf).

## Compléments exacts de clôture : HT, pick-freeze et groupes absents

Ils utilisent les mêmes moyennes finalisées et n'ajoutent aucune réplication.
Les helpers, preuves et reçus sont sous
`result/sequential_validation_night_20261209T223952Z/independent_ht_audit/`.
Avec le reviewer principal, les variances théoriques des 585 cellules sont
couvertes. L'accord empirique reste une vérification à précision finie.

Pour T=N^-2 sum_ij h(X_i,Y_j), deux pools iid indépendants, noyau symétrique,
theta=E h, a=Var(E[h|X]), b=Var(h), la décomposition de Hoeffding donne
Var(T)=2a/N+(b−2a)/N². Les moments jusqu'à l'ordre 4 sont aussi calculés par
partitions des indices X/Y : chaque paire de partitions contribue son produit
de noyaux intégré, multiplié par les factorielles décroissantes (N)_k(N)_l.
Les 225 paires de partitions d'ordre 4 donnent le quatrième moment exact,
sans hypothèse gaussienne et sans nouveau tirage.

Pour pick-freeze, conditionnellement au préfixe, Y=(Z1−Z2)²/2 a pour deuxième
moment m4/2+3v²/2, où v et m4 sont les moments centrés conditionnels de Z.
Intégrer sur les préfixes puis soustraire V_t² donne Var(Y). Les deux collections
de V_s−V_t étant indépendantes, leurs variances s'additionnent. Pour le contraste
distributionnel CRN, on énumère la loi jointe des feuilles A/B induite par les
intersections CDF, puis deux blocs indépendants de cette loi jointe.

Pour la poststratification corrigée, C_x=n_x/(N_i*pi_i), zéro si N_i=0,
pi_i=P(N_i>0), r_x=p_x/q_i. Alors EC_x=r_x. Dans une même strate,
E(C_x C_y)=r_x r_y/pi_i + E[1/N_i;N_i>0]/pi_i²*(1[x=y]r_x−r_x r_y).
Entre strates i,j, multiplier r_x r_y par
P(N_i>0,N_j>0)/(pi_i*pi_j), probabilité calculée par inclusion-exclusion.
Cela fournit exactement S=Cov(C). Avec L symétrique, deux blocs indépendants
donnent Var(C0' L C1)=2m' L S Lm+tr(L S L S), m=EC.
Ces contrôles certifient les deux premiers moments des 15 poststratifiés ;
leur quatrième moment reste estimé empiriquement et non certifié.

Le HT rare illustre une limite réelle des diagnostics plug-in : variance
exacte sous-estimée d'un facteur 50,84 par les 1 024 répétitions observées.
Son non-biais exact ne transforme pas ces répétitions en IC normaux calibrés.

## Coarsening, adaptation et coût

Si m(W) est L-Lipschitz dans la valeur numérique v(W), la perte
B_full−B_G = E Var(m(W)|G) est bornée par L² E Var(v(W)|G), en utilisant deux
copies conditionnellement iid. La DP numérique optimise la borne pour son K,
pas la prédiction du risque réel. Les contrôles utilisent m=sin(v), L=1.
Les partitions indexées dyadiques sont imbriquées ; les DP optimales calculées
séparément ne sont jamais présentées comme une hiérarchie. Les masses intra-
groupe q_i/q_g reconstruisent exactement Q ; aucun médoïde n'est substitué.

L'allocation pilotée emploie 8 observations indépendantes par strate, puis
96 observations fraîches, pour un budget total 128. L'oracle, l'uniforme et
la proportionnelle disposent de 128 observations. Le pilote est compté.
Cette expérience porte sur une moyenne stratifiée, pas sur l'optimalité d'une
allocation pour D. La recommandation est conditionnelle à son résultat.

Pour une unité cross-product, le compte théorique brut de positions décodées
est s+2(t−s)+4n(H−t). Les temps NumPy ne sont pas des temps Chronos. Les
innovations moyennées du cas gaussien sont simulées directement avec leur loi
exacte ; le nombre théorique de tirages élémentaires reste distinct.
Le harness des comparateurs de branche prépare aussi des pools naturels que
dense/ANOVA n'utilisent pas ; ce coût est inclus dans les temps mesurés. Les
tirages RNG réellement effectués, outcomes utiles et positions théoriques sont
séparés dans `B_cost_accounting.csv`. Ces temps ne sont donc pas un benchmark
d'implémentations optimisées ni une preuve d'accélération Chronos.

## Limites d'interprétation conservées

- Révélation interne sous Q n'est pas risque de la vraie loi. À X et modèle
  fixés, la simulation n'ajoute pas d'information bayésienne sur le futur réel
  si elle en est conditionnellement indépendante ; elle construit des features.
- E MASE additive dépend des marginales ; un événement conjoint peut dépendre
  de la copule. Le contrôle à marginales identiques le vérifie sans changer
  rétroactivement la cible historique MASE.
- Une rotation Haar complète conserve ED euclidienne. Sélection, pondération
  des échelles et interactions sont des représentations différentes ; sommer
  des divergences marginales de bandes peut perdre la dépendance inter-bandes.
- Ratio B/T et auto-normalisation IS ne sont pas déclarés sans biais. Les nuls,
  dénominateurs dégénérés et contributions négatives restent visibles.
- Le code FPA original @414e97e ne conserve pas de pondération finale p² dans
  le score catégoriel, et code correctement le produit de survie. Sa déduplication
  des extensions brutes change les fréquences : A/B .9/.1, N3, espérance .864.
  Ce fait n'est ni l'exclusion des auto-paires ni un impact publié quantifié.
- Rainforth : réserve sur le reste raffiné, pas réfutation du taux principal.
  Étoré/Carpentier : garanties adaptatives à distinguer du non-biais fini.
  Zhou : L2(L) ne garantit pas L2(L*log U). Franc : pas de borne universelle
  AURC<=2 SELE. La revue des 34 références n'est pas qualifiée d'exhaustive.

## Non implémenté dans cette mission

Acquisition temporelle Chronos complète, MLMC avec allocation par niveau,
Forking Fast continu, profil naturel Chronos, nouvelles sondes internes,
backtests nécessitant le modèle et benchmark prospectif. Les contrôles de
coarsening ne sont pas une démonstration d'efficacité MLMC. Les trajectoires
historiques greedy ne sont pas converties en profil naturel intégré. Un contrôle
Gaussien de reconstruction temporelle est effectivement implémenté : 256 unités
extérieures par répétition, pilote indépendant pour choisir un bloc de huit,
évaluation fraîche des détails choisis et des masses des trois blocs restants.
Les positions non détaillées reçoivent la moyenne de leur bloc : cette
reconstruction locale est biaisée, même si sa masse totale reste sans biais.
La précision et les pics sont évalués contre une vérité analytique, et les
positions décodées théoriques sont comptées séparément des temps synthétiques.

## Contrôle des recombinaisons SGA

Dans un DAG, GC est la somme sur toutes les marches dirigées de
alpha^(nombre d'arêtes)*poids_du_noeud_initial, y compris les marches de
longueur zéro. Les sous-marches contiguës distinctes observées dans les
trajectoires forment un sous-ensemble ; soustraire leur poids donne exactement
la contribution des marches non observées. Ce n'est pas leur probabilité.

Contre-exemple contrôlé : root->{a,c}->b->{x,y}, seules root-a-b-x et
root-c-b-y observées, poids1. GC=6+6alpha+6alpha²+4alpha³ ; poids non observé
2alpha²+2alpha³. Àalpha0,1, la moitié des chemins complets est recombinée,
mais moins de0,4% du poids total vient des sous-marches non observées.
La reconstruction sur les48pools natifs est confrontée au score auteur.

## Complément : coordonnée révélée et futur strict

À b fixé, Z=P_b+J_b+S_b et P_b est F_b-mesurable. L'incrément de moyenne
conditionnelle du passé est nul. La linéarité donne delta M_Z=delta M_J+delta M_S,
donc D_Z=D_J+D_S+2E[delta M_J*delta M_S]. Aucun signe de covariance n'est imposé.
Le contrôle exact de clôture porte sur 32 cas de perte numérique fixe H4 ;
il ne transforme pas les anciens outcomes génériques en MASE. Remplacer S_b/H
par sa moyenne sur H-b-1 coordonnées change la cible avec b ; elle ne définit
pas le profil martingale d'un outcome fixe. Le dernier suffixe moyen est vide.
Le [rapport](FPA_SEQUENTIAL_VALIDATION_20261209.md) donne CSV, résidus et reçus.
