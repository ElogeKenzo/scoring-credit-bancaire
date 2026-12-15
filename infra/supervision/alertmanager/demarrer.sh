#!/bin/sh
# Alertmanager ne lit pas l'environnement : la configuration est produite au démarrage.
set -eu
cat > /tmp/alertmanager.yml <<FIN
global:
  smtp_smarthost: "${SMTP_HOST}:${SMTP_PORT}"
  smtp_from: "${SMTP_EXPEDITEUR}"
  smtp_auth_username: "${SMTP_USER}"
  smtp_auth_password: "${SMTP_PASSWORD}"
  smtp_require_tls: true
route:
  receiver: exploitation
  group_by: [alertname]
  repeat_interval: 4h
receivers:
  - name: exploitation
    email_configs:
      - to: "${ALERTE_DESTINATAIRE}"
        send_resolved: true
FIN
exec /bin/alertmanager --config.file=/tmp/alertmanager.yml --storage.path=/alertmanager
