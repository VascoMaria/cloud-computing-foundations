# syntax = docker/dockerfile:1.0-experimental
# DOCKER_BUILDKIT=1 docker build . -f recommendations/Dockerfile -t recommendations --secret id=ca.key,src=ca.key

FROM python

RUN mkdir /AmazonBooks
COPY protobufs /AmazonBooks/protobufs/
COPY booksService /AmazonBooks/booksService/

WORKDIR /AmazonBooks/booksService

RUN pip install -r requirements.txt
RUN python -m grpc_tools.protoc -I ../protobufs --python_out=. \
           --grpc_python_out=. ../protobufs/protobuffs.proto

EXPOSE 50051

ENTRYPOINT [ "python", "booksService.py" ]



