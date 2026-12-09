# Reproduction SGA Mini : préparation et budgets

## Étape Traffic et FRED approuvée le8décembre2026

[Rapport courant](../../docs/reference/SGA_TRAFFIC_FRED_20261208.md).
Le stage `traffic_fred` utilise les14datasets figés comme inventaire, mais
s'arrête après les deux premiers datasets complets/trois graines, même si le
gate passe. Les autres paramètres et les captures du pilote sont conservés.
Le budget approuvé24h murales/20h worker/2Gio/12Gio référence un manifeste
d'implémentation versionné ; le gel initial et les snapshots restent intacts.

```powershell
$sgaPython = '.\result\sga_preparation_20261208T170915Z\environment\Scripts\python.exe'
$sgaBudget = 'result/sga_preparation_20261208T170915Z/budget_traffic_fred_APPROVED_20261208T194059Z.json'
& $sgaPython scripts/runs/run_chronos_sga_reproduction.py --root result/sga_preparation_20261208T170915Z --mode check --budget $sgaBudget
& $sgaPython scripts/runs/run_chronos_sga_reproduction.py --root result/sga_preparation_20261208T170915Z --mode run --budget $sgaBudget
```

Le lancement en cours possède un verrou exclusif. Le mode check ci-dessus
sélectionne le gel de cette étape sans inférence. Le mode check sans budget
désigne le gel initial, et refuse correctement une implémentation ultérieure
qui ne correspond plus à ses empreintes. Une reprise conserve les durées
cumulées et le départ mural d'approbation ; elle ne renouvelle pas les plafonds.

Les instructions suivantes décrivent la phase préparatoire historique.

[Rapport et limites](../../docs/reference/SGA_PREPARATION_20261208.md).
Le panel v1 fixe l'ordre des 14 datasets, trois graines, les références du
tableau 6, les révisions et le seuil sur la moyenne des graines. Aucun argument
de sélection de séries ou d'ajustement de score n'est exposé.

Préparation uniquement, sans modèle :

```powershell
uv venv --python 3.12 result/sga_preparation_20261208T170915Z/environment
uv pip install --python result/sga_preparation_20261208T170915Z/environment/Scripts/python.exe --torch-backend cpu -r configs/sga_reproduction/requirements.txt
```

L'environnement nommé ci-dessus existe déjà : ne pas le recréer pour une
simple vérification. Pour reproduire la préparation dans une destination neuve,
remplacer cette racine de façon cohérente dans toutes les commandes :

```powershell
$sgaPython = '.\result\sga_preparation_20261208T170915Z\environment\Scripts\python.exe'
& $sgaPython scripts/runs/prepare_chronos_sga_reproduction.py --root result/sga_preparation_20261208T170915Z --author result/sga_sources_20261208/SGA
& $sgaPython scripts/runs/run_chronos_sga_reproduction.py --root result/sga_preparation_20261208T170915Z --mode check
```

`check` vérifie le gel final, les données, sources, poids et versions sans
charger de modèle. Le gel final et les audits de livraison sont spécifiques à
la racine fournie ; suivre `REPRODUCE.md` pour les reconstruire et les valider.
Les données sont téléchargées à une révision précise, ETT à un commit précis.
Les sauvegardes de cibles sont distinctes des contextes.

Le stage `pilot_first_batch` exécute seulement les deux passes du premier lot
Traffic / graine 455555, sans lecture des cibles ni classement. `campaign`
utilise les mêmes checkpoints puis l'ordre complet, avec revue automatique
des écarts moyens non-Traffic. Trois graines n'établissent pas un test statistique.

**Exécution future, seulement après approbation explicite du budget :**

```powershell
& $sgaPython scripts/runs/run_chronos_sga_reproduction.py --root result/sga_preparation_20261208T170915Z --mode run --budget result/sga_preparation_20261208T170915Z/APPROVED_BUDGET.json
```

Ce fichier approuvé n'existe pas à la livraison. Les propositions comportent
`researcher_approved: false`, le hash de `ready_for_budget.json`, le stage,
les plafonds muraux, processus modèle et octets. Le lanceur refuse une
proposition non approuvée, un gel modifié et tout dépassement de budget.
Changer une implémentation/version après gel exige une nouvelle préparation
et une nouvelle revue ; ne pas modifier silencieusement les marqueurs.

Une passe finalisée est vérifiée et réutilisée. Si un dossier `.pending-*`
de génération existe, préserver son raw : le lanceur demande récupération
hors modèle avant un éventuel nouveau tirage, au lieu de le remplacer.
Le dépôt auteur et ses sorties historiques ne sont jamais modifiés.
