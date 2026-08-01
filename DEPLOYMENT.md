# VPS deployment

This stack expects a Linux VPS with Docker Engine and the Docker Compose plugin.
MySQL and Flask are private; only the container Nginx port is published.

## 1. VPS preparation

Install Docker from Docker's official repository, create a non-root deployment
user, and allow only SSH, HTTP and HTTPS through the firewall:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

Clone or copy the project to a directory such as `/opt/tounbot`. Do not copy a
developer `.env` file.

## 2. Production secrets

```bash
cd /opt/tounbot
cp .env.production.example .env.production
chmod 600 .env.production
openssl rand -base64 48
openssl rand -base64 36
```

Use different generated values for `SECRET_KEY`, `DB_PASSWORD`, and
`MYSQL_ROOT_PASSWORD`. Set a strong admin password and the final public origin
in `CORS_ORIGINS`. Never commit `.env.production`.

For an HTTP-only pre-DNS test, set:

```env
CORS_ORIGINS=http://VPS_IP
SESSION_COOKIE_SECURE=false
```

For production behind HTTPS, use:

```env
CORS_ORIGINS=https://chat.example.com
SESSION_COOKIE_SECURE=true
```

## 3. First deployment

```bash
docker compose --env-file .env.production -f compose.prod.yaml config
docker compose --env-file .env.production -f compose.prod.yaml build
docker compose --env-file .env.production -f compose.prod.yaml up -d
docker compose --env-file .env.production -f compose.prod.yaml ps
docker compose --env-file .env.production -f compose.prod.yaml logs -f app
```

The SQL schema is applied by MySQL only when its data volume is first created.
After the services are healthy, import the approved scraped dataset:

```bash
docker compose --env-file .env.production -f compose.prod.yaml \
  exec app python data_loader.py
```

Check:

```bash
curl -fsS http://127.0.0.1/api/health
```

## 4. Domain and HTTPS

Point the domain's A/AAAA record to the VPS. TLS should terminate in the VPS's
existing reverse proxy, a provider load balancer, or Cloudflare before public
launch. When using a host-level Nginx/Certbot proxy, change `HTTP_PORT` to an
unused local port and bind it to loopback in `compose.prod.yaml`, then proxy the
domain to that port.

Do not expose ports 3306 or 5000 in the firewall or Compose file.

After HTTPS works, verify that `CORS_ORIGINS` exactly matches the HTTPS origin
and `SESSION_COOKIE_SECURE=true`, then recreate the app:

```bash
docker compose --env-file .env.production -f compose.prod.yaml up -d --force-recreate app
```

## 5. Backups

Make the helper executable and run it from the project directory:

```bash
chmod +x scripts/backup-db.sh
./scripts/backup-db.sh
```

Copy encrypted backups off the VPS. A backup stored only on the same VPS is not
a disaster-recovery backup. Schedule the script with cron and apply retention.

Restore into a maintenance environment first:

```bash
gunzip -c backups/tounbot-TIMESTAMP.sql.gz | \
docker compose --env-file .env.production -f compose.prod.yaml exec -T mysql \
  mysql -utounbot -p tt_chatbot_b2b
```

## 6. Updates and rollback

Before every update:

```bash
./scripts/backup-db.sh
git rev-parse HEAD
```

Deploy:

```bash
git pull --ff-only
docker compose --env-file .env.production -f compose.prod.yaml build app
docker compose --env-file .env.production -f compose.prod.yaml up -d
docker compose --env-file .env.production -f compose.prod.yaml ps
```

To roll back application code, check out the previously recorded commit and
rebuild `app`. Do not delete `mysql_data`. Database schema changes need explicit
forward and rollback migrations before future releases.

## Operations

```bash
# Status
docker compose --env-file .env.production -f compose.prod.yaml ps

# Logs
docker compose --env-file .env.production -f compose.prod.yaml logs --tail=200 app

# Restart application only
docker compose --env-file .env.production -f compose.prod.yaml restart app

# Stop containers without deleting data
docker compose --env-file .env.production -f compose.prod.yaml down
```

Never run `docker compose down -v` on production unless permanent database
deletion is explicitly intended and a verified backup exists.
