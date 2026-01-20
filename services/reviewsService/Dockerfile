# syntax = docker/dockerfile:1.0-experimental


FROM python

RUN mkdir /AmazonBooks
COPY protobufs /AmazonBooks/protobufs/
COPY reviewService /AmazonBooks/reviewsService/

WORKDIR /AmazonBooks/reviewsService

RUN pip install -r requirements.txt
RUN python -m grpc_tools.protoc -I ../protobufs --python_out=. \
           --grpc_python_out=. ../protobufs/protobuffs.proto

EXPOSE 50052

ENTRYPOINT [ "python", "reviewsService.py" ]
