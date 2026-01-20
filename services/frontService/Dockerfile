# syntax = docker/dockerfile:1.0-experimental

FROM python

RUN mkdir /AmazonBooks
COPY protobufs /AmazonBooks/protobufs/
COPY frontService /AmazonBooks/frontService/

WORKDIR /AmazonBooks/frontService
RUN pip install -r requirements.txt
RUN python -m grpc_tools.protoc -I ../protobufs --python_out=. \
           --grpc_python_out=. ../protobufs/protobuffs.proto

EXPOSE 50000
ENV FLASK_APP=frontService.py

ENTRYPOINT [ "python", "frontService.py" ]
