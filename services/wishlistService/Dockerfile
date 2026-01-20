# syntax = docker/dockerfile:1.0-experimental


FROM python

RUN mkdir /AmazonBooks
COPY protobufs /AmazonBooks/protobufs/
COPY wishlistService /AmazonBooks/wishlistService/

WORKDIR /AmazonBooks/wishlistService

RUN pip install -r requirements.txt
RUN python -m grpc_tools.protoc -I ../protobufs --python_out=. \
           --grpc_python_out=. ../protobufs/protobuffs.proto

EXPOSE 50054

ENTRYPOINT [ "python", "wishlist.py" ]