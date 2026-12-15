import csv
from datetime import datetime
from statistics import mean

with open("data/deployments.csv", newline="") as f:
    rows = list(csv.DictReader(f))

commits = [datetime.fromisoformat(r["commit_time"]) for r in rows]
deploys = [datetime.fromisoformat(r["deploy_time"]) for r in rows]
failed = [r["success"].strip().lower() != "true" for r in rows]
restore = [float(r["restore_minutes"]) for r, ko in zip(rows, failed) if ko]
lead = [(d - c).total_seconds() / 60 for c, d in zip(commits, deploys)]
days = max((max(deploys) - min(deploys)).days, 1)

print(f"Frequence de deploiement : {len(rows) / days * 7:.1f} par semaine")
print(f"Delai de mise en production (moyen) : {mean(lead):.0f} min")
print(f"Taux d'echec des changements : {sum(failed) / len(rows) * 100:.0f} %")
print(f"Temps de restauration (moyen) : {mean(restore) if restore else 0:.1f} min")