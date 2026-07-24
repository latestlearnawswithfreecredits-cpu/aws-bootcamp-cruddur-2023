#!/usr/bin/env bash

# ============================================
# Skript: up.sh
# Beschreibung: Startet erforderliche Docker-Container, falls sie noch nicht laufen.
# ============================================

# Liste der zu überprüfenden Container-Namen
CONTAINERS=(
  backend-flask
  frontend-react-js
  dynamodb-local
  postgres
  xray-daemon
)

# Überprüfen, ob einer der erforderlichen Container bereits läuft
RUNNING_CONTAINERS=$(docker ps --filter "name=${CONTAINERS[*]}" -q)

if [[ -z "$RUNNING_CONTAINERS" ]]; then
  echo "Docker-Container werden gestartet..."
  docker compose -f docker-compose.yaml up -d "${CONTAINERS[@]}"
else
  echo "Erforderliche Container laufen bereits."
fi