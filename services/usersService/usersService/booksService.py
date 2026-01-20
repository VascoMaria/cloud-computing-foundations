from concurrent import futures
import grpc
from grpc_interceptor import ExceptionToStatusInterceptor
from grpc_interceptor.exceptions import NotFound
from datetime import datetime
import os
from google.oauth2 import service_account
import json, os
from protobuffs_pb2 import (BookRequest,Book,CreateBookResponse,Review)
import protobuffs_pb2_grpc
from config import db


import sqlite3


class BooksService(protobuffs_pb2_grpc.BookServiceServicer):
    
    
    
    def GetBook(self, request, context):
        print("request: ", request)
        print("context", context)

        #db_file = os.path.join('/home/evanevy/CloudComputing/Projeto/DB/books.db')   

        dir_path = os.path.dirname(os.path.realpath(__file__))
        db_file = os.path.join(dir_path, 'books.db')     
        conn = sqlite3.connect(db_file)
        # Criar um cursor
        cursor = conn.cursor()

        # Executar a consulta SQL
        cursor.execute("SELECT * FROM books_data WHERE title = ?", (request.title,))

        # Obter o primeiro resultado
        row = cursor.fetchone()
        print("row = ", row)

        # Fechar o cursor e a conexão
        cursor.close()
        conn.close()
        
        # Se houver um resultado
        if row is not None:
            # Converter a tupla em um objeto recommendations_pb2.Book usando _book_to_proto
            print("antes to book:toProto")
            proto_book =Book(
                title = row[0],
                description=row[1],
                authors=row[2],
                image=row[3],
                previewLink=row[4],
                publisher=row[5],
                publisherDate=None,
                infoLink=row[7],
                categories=row[8],
                ratingsCount=row[9]
                        )
            print("depois to book:toProto")

            # Retornar o objeto recommendations_pb2.Book
            return proto_book
        else:
            # Se não houver resultado, retornar um objeto vazio
            proto_book =Book(
                title = None,
                description=None,
                authors=None,
                image=None,
                previewLink=None,
                publisher=None,
                publisherDate=None,
                infoLink=None,
                categories=None,
                ratingsCount=None
                        )
            return proto_book



    def CreateBook(self, request, context):
        
        try:
            new_book = request
            db_file = os.path.join('/home/evanevy/CloudComputing/Projeto/DB/books.db')
            conn = sqlite3.connect(db_file)
            
            cursor = conn.cursor()

            cursor.execute("INSERT INTO books_data (title, description, authors, image, previewLink, publisher, publishedDate, infoLink, categories, ratingsCount) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
                        (new_book.title, str(new_book.description), str(new_book.authors), new_book.image,new_book.previewLink, new_book.publisher,new_book.publisherDate, new_book.infoLink, new_book.categories, new_book.ratingsCount))
            print("passei o insert")
            
            
            conn.commit()
            cursor.close()
            conn.close()
            return CreateBookResponse(msg="Success")
        
        except Exception as e:
            # Em caso de erro, imprimir o erro e retornar um status de falha
            print("Erro Aqui no Reco:", e)
            return CreateBookResponse(msg="Failed")

    def UpdateBook(self, request, context):
        try:
            updated_book = request
            db_file = os.path.join('/home/evanevy/CloudComputing/Projeto/DB/books.db')
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            cursor.execute("UPDATE books_data SET description = ?, authors = ?, image = ?, previewLink = ?, publisher = ?, publishedDate = ?, infoLink = ?, categories = ?, ratingsCount = ? WHERE title = ?", 
                        (str(updated_book.description), str(updated_book.authors), updated_book.image, updated_book.previewLink, updated_book.publisher, updated_book.publisherDate, updated_book.infoLink, updated_book.categories, updated_book.ratingsCount, updated_book.title))

            conn.commit()
            cursor.close()
            conn.close()
            return CreateBookResponse(msg="Success")
        
        except Exception as e:
            # Em caso de erro, imprimir o erro e retornar um status de falha
            print("Erro na atualização do livro:", e)
            return CreateBookResponse(msg="Failed")

    def DeleteBook(self, request, context):
        try:
            book = request
            print("Tou dentro do delete",book.title)
            db_file = os.path.join('/home/evanevy/CloudComputing/Projeto/DB/books.db')
            conn = sqlite3.connect(db_file)
            
            cursor = conn.cursor()
            cursor.execute("DELETE FROM books_data WHERE title = ?", (book.title,))
            
            conn.commit()
            print("passei o delete ")
            cursor.close()
            conn.close()
            return CreateBookResponse(msg="Success")
        except Exception as e:
            print("Erro ao deletar livro:", e)
            return CreateBookResponse(msg="Failed")





"""
    # Função auxiliar para converter objeto Book SQLAlchemy em mensagem protobuf
    def _book_to_proto(self, book_data):
        # Separar os autores em uma lista
        #authors_list = book_data[2][1:-1].split(",") if book_data[2] else []
        
        # Criar a mensagem Authors
        #authors_message = recommendations_pb2.Authors()
        #authors_message.author.extend(authors_list)

        # Criar a mensagem Book
        book_message = recommendations_pb2.Book(
            title=book_data[0],
            description=book_data[1],
            authors=(book_data[2]),
            image=book_data[3],
            preview_link=book_data[4],
            publisher=book_data[5],
            publisherDate=book_data[6],
            infoLink=book_data[7],
            categories= (book_data[8]),
            ratingsCount=book_data[9],
            timestamp=book_data[10]
        )

        return book_message

"""
def serve():
    interceptors = [ExceptionToStatusInterceptor()]
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10), interceptors=interceptors
    )
    protobuffs_pb2_grpc.add_BookServiceServicer_to_server(
        BooksService(), server
    )

    server.add_insecure_port("[::]:50051")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()