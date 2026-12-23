# On part de l'image officielle Apache (Hadoop, Java 17 et Python 3 inclus)
FROM apache/hadoop:3.5.0

# Dossier où HDFS rangera ses données
USER root
RUN mkdir -p /data && chown hadoop:users /data
USER hadoop

# Nos 4 fichiers de configuration remplacent ceux d'origine
COPY --chown=hadoop:users config/ /opt/hadoop/etc/hadoop/
