# Note superviseur — FPA spécialisée et risque réel

**Question.** Les interventions sur le premier token de Chronos permettent-elles de mieux classer les erreurs réelles que SGA ? Test sur 64 nouveaux IDs originaux, quatre datasets ×16, C512/H32, forecast naturel N60 identique. Développement séparé : 80 train/32 validation. Scores et modèles verrouillés avant extraction des futurs. MASE brute, pas log-MASE ; AURC basse préférable. Ni amélioration du forecast ni calibration garantie de la loi réelle.

| Méthode | AURC | Chemins/fenêtre | Coût s/fenêtre* |
|---|---:|---:|---:|
| SGA original 3×K20 | 0,97718 | 60 | 3,220 |
| SGA renforcé 35×K20 | 0,97023 | 700 | 31,740 |
| FPA r_q spécialisée seule | 0,89654 | 700 | 17,926 |
| Combinaison primaire | 0,86200 | 1 340 | 47,631 |
| Passif sélectionné sur validation | 0,93599 | 60 | 2,039 |
| MC naturel supplémentaire | 0,91606 | 700 | 17,941 |
| Contrôle passif7 apparié / FPA7 | 0,86436 / 0,86337 | 700 / 700 | 19,134 / 19,112 |
| SD seule, classement descriptif test | 0,85611 | 60 | 2,039 |

*Reconstructions à partir des composants mesurés, pas exécutions autonomes de chaque méthode. Les 64 acquisitions conjointes sont réellement chronométrées : 3 054,74 s jusqu'à finalisation. Aucun critère de coût égal pour juger la performance.

**Performance.** FPA seule contre SGA : −8,25 % d'AURC, IC95 de Δ [−0,16621 ; −0,00222], trois datasets favorables sur quatre ; contraste secondaire préspécifié, IC non simultané. Combinaison contre SGA : −11,79 %. Mais le contraste **primaire** contre le passif choisi donne −7,91 %, IC [−0,16285 ; +0,01172], seulement 2/4 datasets favorables. L'apport incrémental général reste indéterminé. SD seule fait mieux que la combinaison ; le meilleur classement test n'est pas resélectionné comme primaire.

**Attribution.** À 700 chemins et sept features de chaque côté, gain FPA 0,11 %, IC [−0,00567 ; +0,00258]. Le contrôle à deux features ne conclut pas davantage. Le forçage n'a pas d'avantage propre démontré. r_q vise la même espérance que le MC naturel ; le score entre groupes est faible et bruité (médiane Ŝ_loss 1,58 %). Neuf fenêtres ont une strate absente dans un bloc naturel, traitée sans renormalisation. Les régimes contextuels suggèrent des différences, sans spécialisation validée.

**Efficacité et fiabilité.** Non établies à temps égal : aucun contrôle end-to-end apparié en temps. Coût modèle total 2,50 h ; 230 400 nouvelles trajectoires, anciennes prévisions réutilisées exactement. 567 tests passent, cinq warnings de retry Windows ; 456 vérifications de reproduction compacte. Correction confirmée d'annulation numérique de variance : impact ≤1,1e−14 sur 960 positions historiques, AURC inchangées. Aucun Git d'écriture, ni nouvelle installation ni téléchargement. Les calculs en arrière-plan comptent ; seule l'inactivité Codex vérifiée est exclue.

**Deux phrases défendables.** « Un score de risque FPA spécialisé dépasse SGA sur 64 nouvelles sources, avec un gain secondaire préspécifié de 8,25 %, au prix de chemins supplémentaires. » « Nous ne démontrons pas encore une information propre aux interventions : les contrôles passifs appariés restent proches et le critère primaire d'apport incrémental n'est pas atteint. »

**Unique suite proposée, non lancée.** 90 min offline, zéro inférence, sur le développement historique uniquement : correction résiduelle compacte FPA avec crossfit par source et contrôle passif de capacité appariée. Falsificateur : gain validation <5 % ou majorité de plis défavorables. Autorisation explicite du chercheur avant lancement ; aucune sélection supplémentaire sur ce test.

[Rapport complet](FPA_SGA_RISK_NIGHT_20261207.md), [preuves et reproduction](../../result/sga_risk_night_20261207T182651Z/REPRODUCE.md), [note PDF une page](../../result/sga_risk_night_20261207T182651Z/review_assets/task_risk_brief_one_page.pdf).
