#!/usr/bin/env bash
# Runs inside Ubuntu (WSL2). Installs Frappe bench natively (no Docker) and the aintrix_os app.
set -euo pipefail
REPO="$(realpath "$1/../..")"  # folder containing apps/ ; adjusted below
[ -d "$1/apps/aintrix_os" ] && REPO="$1"
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y git curl build-essential redis-server mariadb-server mariadb-client \
  libmariadb-dev pkg-config xvfb libfontconfig wkhtmltopdf cron sudo ca-certificates
id frappe >/dev/null 2>&1 || useradd -m -s /bin/bash frappe
echo 'frappe ALL=(ALL) NOPASSWD:ALL' >/etc/sudoers.d/frappe
service mariadb start; service redis-server start
mariadb -e "ALTER USER 'root'@'localhost' IDENTIFIED BY 'aintrix_root'; FLUSH PRIVILEGES;" 2>/dev/null || true
cat >/etc/mysql/mariadb.conf.d/99-frappe.cnf <<C
[mysqld]
character-set-client-handshake=FALSE
character-set-server=utf8mb4
collation-server=utf8mb4_unicode_ci
[mysql]
default-character-set=utf8mb4
C
service mariadb restart
cp -r "$REPO" /home/frappe/aintrix_src && chown -R frappe:frappe /home/frappe/aintrix_src
sudo -iu frappe bash <<'U'
set -euo pipefail
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt-get install -y nodejs && sudo npm i -g yarn
uv tool install frappe-bench --python 3.14
bench init --frappe-branch version-16 --python "$(uv python find 3.14)" --skip-redis-config-generation frappe-bench
cd frappe-bench
bench get-app --branch version-16 erpnext
bench get-app /home/frappe/aintrix_src/apps/aintrix_os
bench new-site aintrix.localhost --mariadb-root-password aintrix_root --admin-password admin --install-app erpnext --install-app aintrix_os
bench use aintrix.localhost
echo "SETUP DONE. Start with: wsl -d Ubuntu -u frappe -- bash -lc 'cd ~/frappe-bench && bench start'"
U
