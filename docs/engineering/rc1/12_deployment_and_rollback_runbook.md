# Report 12: Deployment & Rollback Operational Runbook

**Document Reference:** `docs/engineering/rc1/12_deployment_and_rollback_runbook.md`  
**Target Scope:** Production / Staging Deployment, Database Backups, Health Monitoring & Emergency Rollback  
**Verification Date:** 23 November 2026  

---

## 1. Prerequisites & Environment Setup

1. **Hardware & Operating System:**
   - Linux (Ubuntu 22.04 LTS / Debian 12 recommended) or Windows Server with Docker Engine.
   - Minimum 4 CPU cores, 16 GB RAM, 100 GB NVMe SSD storage.
2. **Container Infrastructure:**
   - Docker Engine 24.0+ & Docker Compose v2.
   - MariaDB 11.8 container (volume mounted to persistent NVMe).
   - Redis 8.6 Alpine (persisted cache and queue volumes).
3. **Protected Baseline Invariant:**
   - Baseline site `aintrix-phase2.localhost` (port 18087) is protected and MUST NEVER be targeted for active migrations or developmental mutations.

---

## 2. Deployment Procedure (Step-by-Step)

```bash
# 1. Pull latest verified release candidate tag
git checkout tags/v1.0.0-rc1

# 2. Verify environment configuration and secrets
# Secrets must reside in /etc/aintrix/secrets or %LOCALAPPDATA%/AINTRIX/phase2/
test -f /etc/aintrix/secrets/workflow-admin
test -f /etc/aintrix/secrets/db-root

# 3. Create pre-deployment retained database snapshot
docker exec -w /home/frappe/frappe-bench/sites aintrix-phase2-backend-1 \
  /home/frappe/frappe-bench/env/bin/python create_retained_lab_backup.py

# 4. Copy updated application source into container
docker cp apps/aintrix_os aintrix-phase2-backend-1:/home/frappe/frappe-bench/apps/

# 5. Run database schema migrations
docker exec -w /home/frappe/frappe-bench aintrix-phase2-backend-1 \
  bench --site aintrix-phase2-workflow.localhost migrate

# 6. Restart backend workers to reload Python code
docker restart aintrix-phase2-backend-1

# 7. Post-deployment smoke test
python infra/scripts/benchmark_end_to_end_http.py
```

---

## 3. Post-Deployment Verification & Health Checks

1. **Ping Endpoint:**
   - `GET /api/method/frappe.auth.get_logged_user` must return HTTP 200 with response time < 150ms.
2. **Financial Ledger Integrity:**
   - `GET /api/method/aintrix_os.finance_governance.get_trial_balance_reconciliation?company=Workflow Test Venture&from_date=2026-01-01&to_date=2026-12-31` must return HTTP 200 with zero variance.
3. **Disaster Recovery Parity:**
   - Verify that background queue workers (`aintrix-phase2-queue-short-1`, `aintrix-phase2-queue-long-1`) and scheduler are actively processing jobs without accumulating failed jobs.

---

## 4. Emergency Rollback Runbook

If a deployment fails health checks, schema errors occur, or unauthorized data drift is detected:

```bash
# 1. Immediately pause background scheduler and incoming traffic
docker exec aintrix-phase2-backend-1 bench --site aintrix-phase2-workflow.localhost pause-scheduler
docker stop aintrix-phase2-workflow-routing

# 2. Identify the pre-deployment sealed backup directory
LATEST_BACKUP=$(docker exec aintrix-phase2-backend-1 ls -td /home/frappe/frappe-bench/sites/.aintrix-retained-backups/* | head -n 1)
echo "Rolling back to: $LATEST_BACKUP"

# 3. Restore database from sealed archive
docker exec -i -w /home/frappe/frappe-bench aintrix-phase2-backend-1 \
  bench --site aintrix-phase2-workflow.localhost restore "$LATEST_BACKUP"/*-database.sql.gz \
  --with-public-files "$LATEST_BACKUP"/*-files.tar \
  --with-private-files "$LATEST_BACKUP"/*-private-files.tar \
  --db-root-password "$DB_ROOT_PASSWORD"

# 4. Re-enable scheduler and resume traffic
docker exec aintrix-phase2-backend-1 bench --site aintrix-phase2-workflow.localhost enable-scheduler
powershell -ExecutionPolicy Bypass -File infra/scripts/recreate_workflow_frontend.ps1

# 5. Verify restored state
python -c "import urllib.request; resp = urllib.request.urlopen('http://127.0.0.1:18088'); print('Restored Status:', resp.status)"
```
