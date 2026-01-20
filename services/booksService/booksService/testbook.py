import unittest
import grpc
import protobuffs_pb2
from protobuffs_pb2_grpc import BookServiceStub
from google.cloud import bigquery
import json, os

# Importe o módulo que contém a lógica do seu front service


frontservice_host = os.getenv("FRONTSERVICE_HOST", "localhost")
booksService_channel = grpc.insecure_channel(f"{frontservice_host}:50051")
booksService_client = BookServiceStub(booksService_channel)

class TestBookService(unittest.TestCase):
    def setUp(self):
        # Configurar o cliente BigQuery
        self.client = bigquery.Client()

    def test_add_book(self):
        # Teste para adicionar um livro
        title = "Test Book"
        description = "This is a test book"
        authors = ["Test Author"]
        book = protobuffs_pb2.Book(title=title, description=description, authors=authors)

        # Adicionar o livro usando o serviço de livros
        response = booksService_client.CreateBook(book)
        self.assertEqual(response.msg, "Success")

        # Verificar se o livro foi adicionado corretamente
        added_book = self.get_book_from_bigquery(title)
        self.assertIsNotNone(added_book)
        self.assertEqual(added_book['title'], title)
        self.assertEqual(added_book['description'], description)
        self.assertEqual(added_book['authors'], authors)


    def test_delete_book(self):
        # Teste para excluir um livro
        title = "Test Book"
        # Excluir o livro usando o serviço de livros
        response = booksService_client.DeleteBook(protobuffs_pb2.Book(title=title))
        self.assertEqual(response.msg, "Success")

        # Verificar se o livro foi excluído corretamente
        deleted_book = self.get_book_from_bigquery(title)
        self.assertIsNone(deleted_book)

    def get_book_from_bigquery(self, title):
        # Método auxiliar para obter um livro do BigQuery
        query = """
        SELECT title, description, authors, image, previewLink, publisher, publishedDate, infoLink, categories, ratingsCount
        FROM `cloud-computing-415716.TrabalhoNuvem.books_data2`
        WHERE title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("title", "STRING",title)
            ]
        )
        
        query_job = self.client.query(query, job_config=job_config)
        rows = list(query_job)  # Wait for the query to complete.
        if not rows:
            return None
        row = rows[0]
        book = {
            'title': row[0],
            'description': row[1],
            'authors': row[2].split(',')
        }
        return book

if __name__ == '__main__':
    unittest.main()
