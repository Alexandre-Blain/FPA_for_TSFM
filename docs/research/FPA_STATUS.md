# État du projet — 3 décembre 2026

**Audit des conclusions terminé; campagne H1/H2 arrêtée au gate E.**
Lire l'[audit des biais](../reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md), puis le
[rapport corrigé](../reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)
et le [handoff](FPA_HANDOFF.md).

**Observé : aucun gain primaire robuste dans le classement log-Ridge testé.**
Cela ne démontre pas une absence d'information FPA. Les tests à quatre blocs
dataset ne peuvent atteindre5% (p minimale0,0625). H2 ne répond pas à la
question primaire à coût égal : le MC consomme1,879 fois le temps de Neyman.
Le récit précédent était trop général. Résultat secondaire favorable omis,
extrapolations de risque et absence de contrôle full-suffix sont désormais
explicites; aucun primaire ni modèle n'a été remplacé après observation.

Campagne : `result/incremental_campaign_20261126T132759Z/`, résultats `analysis_v2/`.
H1 complet320/320 :153 train,51 validation,52 test interne,64 Weather OOD.
H2 complet29/36 :9 London/9 Electricity/9 Weather/2 Traffic, références N2000;
11 fenêtres à dix répétitions. Les7 autres fenêtres sont préservées et exclues.
La réduction équilibrée prévue a échoué. Temps57 624,883 s, soit24,883 s
au-delà de16 h : **conformité au temps en échec**, sans nouvelle inférence.
Les29 tables et toutes les sorties scientifiques historiques restent inchangées.

Audit du3 décembre : `result/bias_audit_20261203/`.
Les valeurs primaires et poids/conditionnements se reproduisent; aucune nouvelle
fuite de cibles test trouvée. L'énumération indépendante d'une loi avec mémoire
valide les deux partitions à3,33×10⁻¹⁶ près. Une garde RNG insuffisante est
corrigée : rejet des seeds CPU équivalents32 bits; **aucune collision parmi
les30 225 objets finalisés**. Scopes distincts ne signifient pas indépendance prouvée.
Suite offline : **322 tests réussis en237,58 s**;62 Markdown/233 liens locaux
valides dans `canonical_links.json`. Le sampler et les modules scientifiques gelés n'ont
pas changé; l'ancien audit brut n'a pas été réécrit.

**Limites ouvertes :** cible log différente de la perte brute, sondes sensibles
aux échelles hors entraînement, davantage de coefficients M3, un seul dataset OOD,
canaux corrélés, exposition potentielle in-domain au préentraînement,
IC conditionnels aux fits, null40/20 contre alternatives40/40, pilote H2 partagé,
référence finie et coûts partiels. Voir l'audit pour les conséquences précises.

Une seule suite proposée, **non autorisée/non exécutée** : diagnostic offline
d'appariement H2 sur les pools existants,2 h de travail/30 min CPU/0 s modèle,
avec critère d'échec prédéfini. Revue chercheur avant exécution.
Handout courant régénéré avec pièces scientifiques explicites, sans archives.
Branche `main`, HEAD audité/pré-commit chercheur
`f34ccd4b5f0a34e62f83cdefba928aa1cd11901d`; aucun Git write Codex.
