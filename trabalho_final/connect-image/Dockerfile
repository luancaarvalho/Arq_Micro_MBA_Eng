FROM confluentinc/cp-kafka-connect:7.4.0

USER root

ENV CONNECT_PLUGIN_PATH="/usr/share/java"

# Dependências
RUN yum install -y unzip curl && yum clean all

# Debezium Postgres
RUN mkdir -p /usr/share/java/debezium-postgres && \
    curl -sSL https://repo1.maven.org/maven2/io/debezium/debezium-connector-postgres/2.3.0.Final/debezium-connector-postgres-2.3.0.Final-plugin.tar.gz \
     -o /tmp/debezium.tar.gz && \
    tar -xzf /tmp/debezium.tar.gz -C /usr/share/java/debezium-postgres && \
    rm /tmp/debezium.tar.gz

# JDBC Sink
RUN mkdir -p /usr/share/java/kafka-connect-jdbc && \
    curl -sSL https://packages.confluent.io/maven/io/confluent/kafka-connect-jdbc/10.7.4/kafka-connect-jdbc-10.7.4.jar \
     -o /usr/share/java/kafka-connect-jdbc/kafka-connect-jdbc.jar && \
    curl -sSL https://jdbc.postgresql.org/download/postgresql-42.6.0.jar \
     -o /usr/share/java/kafka-connect-jdbc/postgresql.jar

# S3 Sink Connector
RUN mkdir -p /usr/share/java/kafka-connect-s3 && \
    curl -sSL https://packages.confluent.io/maven/io/confluent/kafka-connect-s3/10.5.0/kafka-connect-s3-10.5.0.jar \
        -o /usr/share/java/kafka-connect-s3/kafka-connect-s3.jar && \
    curl -sSL https://packages.confluent.io/maven/io/confluent/kafka-connect-storage-common/10.5.0/kafka-connect-storage-common-10.5.0.jar \
        -o /usr/share/java/kafka-connect-s3/kafka-connect-storage-common.jar && \
    curl -sSL https://packages.confluent.io/maven/io/confluent/kafka-connect-s3-format/10.5.0/kafka-connect-s3-format-10.5.0.jar \
        -o /usr/share/java/kafka-connect-s3/kafka-connect-s3-format.jar && \
    curl -sSL https://packages.confluent.io/maven/io/confluent/kafka-connect-storage-partitioner/10.5.0/kafka-connect-storage-partitioner-10.5.0.jar \
        -o /usr/share/java/kafka-connect-s3/kafka-connect-storage-partitioner.jar


# O appuser precisa ser dono de TODOS os plugins
RUN chown -R appuser:appuser /usr/share/java && \
    chmod -R 755 /usr/share/java

# cp-kafka-connect precisa do diretório EXACTO:
ENV CLASSPATH="/usr/share/java/kafka-connect-s3/*:/usr/share/java/*"

COPY connectors/ /app/connectors/
COPY entrypoint-with-bootstrap.sh /entrypoint-with-bootstrap.sh
RUN chmod +x /entrypoint-with-bootstrap.sh

ENTRYPOINT ["/entrypoint-with-bootstrap.sh"]

USER appuser
