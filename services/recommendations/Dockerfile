# syntax = docker/dockerfile:1.0-experimental
# DOCKER_BUILDKIT=1 docker build . -f recommendations/Dockerfile -t recommendations --secret id=ca.key,src=ca.key

FROM python

RUN mkdir /AmazonBooks
COPY protobufs /AmazonBooks/protobufs/
COPY recommendations /AmazonBooks/recommendations/
COPY spark_home /AmazonBooks/spark_home/
WORKDIR /AmazonBooks/recommendations

# Install OpenJDK 17 (or another available version)
RUN apt-get update && \
    apt-get install -y openjdk-17-jdk

# Set environment variables for Google Cloud credentials and Spark
ENV GOOGLE_APPLICATION_CREDENTIALS=/AmazonBooks/recommendations/service-account-file.json
ENV SPARK_HOME=/AmazonBooks/spark_home/spark-3.5.1-bin-hadoop3
ENV PATH="$PATH:$SPARK_HOME/bin"

# Set Java environment variables
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="$JAVA_HOME/bin:$PATH"

# Adjust permissions for spark-submit
RUN chmod -R +x /AmazonBooks/spark_home/spark-3.5.1-bin-hadoop3/bin


RUN pip install -r requirements.txt
RUN python -m grpc_tools.protoc -I ../protobufs --python_out=. \
           --grpc_python_out=. ../protobufs/protobuffs.proto

# Verify Spark installation

EXPOSE 50055

ENTRYPOINT [ "python", "recommendations.py" ]

