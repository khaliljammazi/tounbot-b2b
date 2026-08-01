#!/bin/sh
set -eu

release_dir=/home/ubuntu/tounbot/releases/20260728
deploy_dir=/home/ubuntu/tounbot/current

mkdir -p "$deploy_dir"
tar -xzf "$release_dir/source.tar.gz" -C "$deploy_dir"

groq_key=$(sed -n 's/^GROQ_API_KEY=//p' "$release_dir/groq.env" | head -n 1)
test -n "$groq_key"

db_password=$(openssl rand -hex 24)
root_password=$(openssl rand -hex 24)
secret_key=$(openssl rand -hex 48)
admin_password=$(openssl rand -base64 24 | tr -d '\n')

umask 077
cat > "$deploy_dir/.env" <<EOF
DB_NAME=tt_chatbot_b2b
DB_USER=tounbot
DB_PASSWORD=$db_password
MYSQL_ROOT_PASSWORD=$root_password
SECRET_KEY=$secret_key
ADMIN_USERNAME=admin
ADMIN_PASSWORD=$admin_password
ADMIN_EMAIL=admin@vps-5a311e1c.vps.ovh.net
LLM_PROVIDER=groq
GROQ_API_KEY=$groq_key
GROQ_MODEL=llama-3.3-70b-versatile
CORS_ORIGINS=https://vps-5a311e1c.vps.ovh.net
GUNICORN_WORKERS=2
GUNICORN_THREADS=4
GUNICORN_TIMEOUT=180
LOG_LEVEL=INFO
RAG_TOP_K=5
QDRANT_COLLECTION=tounbot_knowledge
LOCAL_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
WHISPER_MODEL=medium
EOF

cat > /home/ubuntu/tounbot/admin-credentials.txt <<EOF
URL=https://vps-5a311e1c.vps.ovh.net
USERNAME=admin
PASSWORD=$admin_password
EOF

chmod 600 "$deploy_dir/.env" /home/ubuntu/tounbot/admin-credentials.txt
rm -f "$release_dir/groq.env"

cd "$deploy_dir"
sudo docker compose --env-file .env -f compose.vps.yaml config --quiet
sudo docker compose --env-file .env -f compose.vps.yaml build
