# AINTRIX OS - Production Hosting & Deployment Architecture

This document provides the operational runbook and architectural specifications for self-hosting **AINTRIX OS** in staging and production environments on cloud instances (AWS EC2, GCP Compute Engine, Azure VM, Hetzner, DigitalOcean) or on-premise hardware.

---

## 1. System Requirements & Sizing

| Workload Tier | Concurrent Users | CPU Cores | RAM | NVMe SSD Storage |
| :--- | :--- | :--- | :--- | :--- |
| **Small / Venture** | 1 – 25 users | 4 Cores | 8 GB | 80 GB |
| **Standard Enterprise** | 25 – 100 users | 8 Cores | 16 GB | 160 GB |
| **High Availability Group** | 100+ users | 16 Cores | 32 GB | 500 GB |

- **Operating System:** Ubuntu 24.04 LTS, Ubuntu 22.04 LTS, or Debian 12 (Bookworm).
- **Runtime:** Docker Engine 24.0+ and Docker Compose v2.

---

## 2. Ready-to-Host Repository Layout

```text
AINTRIX_OS/
├── docker-compose.yml              # Primary production orchestrator
├── .env.example                    # Host environment & secret template
├── HOSTING.md                      # Hosting and operations runbook (this document)
├── apps/
│   └── aintrix_os/                 # Frappe custom application source
├── deploy/
│   ├── nginx/
│   │   └── aintrix.conf            # Reverse proxy, SSL, and WebSocket proxying
│   ├── mariadb/
│   │   └── my.cnf                  # Tuned MariaDB engine settings (utf8mb4, buffers)
│   ├── scripts/
│   │   ├── init-host.sh            # Automated host bootstrap and secrets provisioning
│   │   ├── backup.sh               # Daily native backup with SHA-256 verification
│   │   └── restore.sh              # Point-in-time disaster recovery restore
│   ├── systemd/
│   │   └── aintrix-os.service      # Auto-start on system boot unit
│   └── backups/                    # Target directory for sealed backup archives
├── infra/
│   └── docker/
│       └── Dockerfile              # Hardened multi-stage container build
└── docs/                           # Architecture, security & RC-1 audit records
```

---

## 3. Quick Start Deployment (3 Steps)

### Step 1: Clone Repository on Server
```bash
git clone https://github.com/your-org/AINTRIX_OS.git /opt/aintrix_os
cd /opt/aintrix_os
```

### Step 2: Initialize Host & Generate Secrets
Run the bootstrap script. It will generate a secure `.env` file with randomized passwords for MariaDB and the Frappe administrator:
```bash
chmod +x deploy/scripts/*.sh
./deploy/scripts/init-host.sh
```

### Step 3: Provision Site & Install Applications
Run the site initialization command inside the backend container:
```bash
docker compose exec backend bench new-site aintrix.localhost \
  --admin-password "$(grep ADMIN_PASSWORD .env | cut -d '=' -f2)" \
  --db-root-password "$(grep DB_ROOT_PASSWORD .env | cut -d '=' -f2)" \
  --install-app erpnext \
  --install-app aintrix_os
```

Access the system at `http://your-server-ip` or `http://your-domain`.

---

## 4. Domain & SSL / HTTPS Setup

1. **DNS Record:** Create an `A Record` pointing your domain (e.g. `erp.yourdomain.com`) to your server's public IP address.
2. **Update `.env`:**
   ```dotenv
   AINTRIX_DOMAIN=erp.yourdomain.com
   AINTRIX_SITE_NAME=erp.yourdomain.com
   LETSENCRYPT_EMAIL=security@yourdomain.com
   ```
3. **Generate Let's Encrypt Certificate:**
   ```bash
   docker compose run --rm certbot certonly --webroot \
     --webroot-path=/var/www/certbot \
     -d erp.yourdomain.com \
     --email security@yourdomain.com \
     --agree-tos --no-eff-email
   ```
4. **Enable HTTPS in Nginx:**
   Uncomment the HTTPS `server` block in `deploy/nginx/aintrix.conf` and reload Nginx:
   ```bash
   docker compose restart frontend
   ```

---

## 5. Automated Backups & Disaster Recovery

### Manual Backup:
```bash
./deploy/scripts/backup.sh
```
This produces:
- SQL database dump (`*-database.sql.gz`)
- Public file uploads (`*-files.tar`)
- Protected private file uploads (`*-private-files.tar`)
- Cryptographic verification manifest (`manifest.sha256`)

### Automated Daily Cron Job:
Add this line to `crontab -e`:
```bash
0 2 * * * /opt/aintrix_os/deploy/scripts/backup.sh >> /opt/aintrix_os/deploy/logs/backup.log 2>&1
```

### Restore from Backup:
```bash
./deploy/scripts/restore.sh deploy/backups/20261125_120000
```

---

## 6. Systemd Auto-Start Service

To start AINTRIX OS automatically on system reboot:
```bash
sudo cp deploy/systemd/aintrix-os.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable aintrix-os.service
```

---

## 7. Health Checks & Verification

- **API Health Check:**
  ```bash
  curl -fsS http://localhost/api/method/ping
  ```
- **Container Logs:**
  ```bash
  docker compose logs -f --tail=100 backend
  ```
- **Locked Assertions Verification:**
  ```bash
  python infra/scripts/test_completion_register.py
  ```
