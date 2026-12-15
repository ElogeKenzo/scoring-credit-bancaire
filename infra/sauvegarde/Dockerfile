FROM postgres:17-alpine
RUN apk add --no-cache gnupg bash
COPY sauvegarder.sh restaurer.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/sauvegarder.sh /usr/local/bin/restaurer.sh \
 && echo "30 1 * * * /usr/local/bin/sauvegarder.sh >> /proc/1/fd/1 2>&1" > /etc/crontabs/root
# Sauvegarde quotidienne à 01:30 (heure du conteneur, UTC), soit 02:30 à Douala.
ENTRYPOINT []
CMD ["crond", "-f", "-l", "8"]
