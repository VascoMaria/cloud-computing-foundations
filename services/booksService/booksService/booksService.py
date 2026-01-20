from concurrent import futures
import grpc
from grpc_interceptor import ExceptionToStatusInterceptor
from grpc_interceptor.exceptions import NotFound
from datetime import datetime
import os 
from google.oauth2 import service_account
import json, os
from prometheus_client import start_http_server, Summary, Histogram, Counter
import protobuffs_pb2 
import protobuffs_pb2_grpc
from google.cloud import bigquery
#from config import db
#import 

# Define Prometheus metrics
REQUEST_TIME = Histogram('books_request_processing_seconds', 'Histogram of request processing time for books service', buckets=(0.1, 0.5, 1, 2, 5, 10))
BOOKS_REQUESTS = Counter('books_requests_total', 'Total number of book requests', ['method'])
BOOKS_CREATED = Counter('books_created_total', 'Total number of books created')
BOOKS_UPDATED = Counter('books_updated_total', 'Total number of books updated')
BOOKS_DELETED = Counter('books_deleted_total', 'Total number of books deleted')
BOOKS_QUERIES = Counter('books_queries_total', 'Total number of book queries')
EXCEPTIONS_COUNT = Counter('books_exceptions_total', 'Total number of exceptions in the books service')
REQUEST_TIME = Summary('request_book_processing_seconds', 'Time spent processing request')
class BooksService(protobuffs_pb2_grpc.BookServiceServicer):
    json_string = os.environ.get('API_TOKEN')
    json_file = json.loads(json_string)
    credentials = service_account.Credentials.from_service_account_info(
    json.loads(os.environ.get("GCP_SERVICE_ACCOUNT_JSON", "{}"))
    )
    client = bigquery.Client(credentials=credentials)

    #client = bigquery.Client()
    
    #dir_path = os.path.dirname(os.path.realpath(__file__))
    #db_file = os.path.join(dir_path, 'books.db')  
    # Decorate function with metric.
    @REQUEST_TIME.time()    
    def GetBook(self, request, context):
        query = """
        SELECT title, description, authors, image, previewLink, publisher, publishedDate, infoLink, categories, ratingsCount
        FROM `cloud-computing-415716.TrabalhoNuvem.books_data2`
        WHERE title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("title", "STRING", request.title)
            ]
        )
        BOOKS_REQUESTS.labels(method='GetBook').inc()  # Increment counter for book requests
        BOOKS_QUERIES.inc()
        try:
            query_job = self.client.query(query, job_config=job_config)
            rows = list(query_job)  # Wait for the query to complete.
            if not rows:
                #context.set_code(grpc.StatusCode.NOT_FOUND)
                #context.set_details(f"Book with the title '{request.title}' not found.")
                proto_book =protobuffs_pb2.Book(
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
                return proto_book  # Return an empty Book object if no rows found

            else:
                # Accessing the first row and using indices to extract values
                row = rows[0]
                proto_book = protobuffs_pb2.Book(
                   title=row[0],  # Access by index
                   description=row[1],
                   authors=row[2],
                   image=row[3],
                   previewLink=row[4],
                   publisher=row[5],
                   publisherDate=row[6] if row[6] is not None else "None",  # Check for None explicitly if field can be null
                   infoLink=row[7],
                   categories=row[8],
                   ratingsCount=row[9]
                )

                # Insert the queried book title into the books searched
                insert_query = """
                INSERT INTO `cloud-computing-415716.TrabalhoNuvem.books_search`
                (title, queried_at)
                VALUES(@title, @queried_at)
                """
                insert_job_config = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("title", "STRING", request.title),
                        bigquery.ScalarQueryParameter("queried_at", "TIMESTAMP", datetime.utcnow().isoformat())
                    ]
                )
                self.client.query(insert_query, job_config=insert_job_config).result()
                return proto_book

        except Exception as e:
            EXCEPTIONS_COUNT.inc()
            print("Error executing query for GetBook:", str(e))
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details('Failed to retrieve book due to an internal error.')
            return None
    # Decorate function with metric.
    @REQUEST_TIME.time()
    def CreateBook(self, request, context):
        BOOKS_REQUESTS.labels(method='CreateBook').inc()
        try:
            # Extract the book data from the request
            new_book = request

            # Define the SQL query for inserting data
            query = """
            INSERT INTO `cloud-computing-415716.TrabalhoNuvem.books_data2`
            (title, description, authors, image, previewLink, publisher, publishedDate, infoLink, categories, ratingsCount)
            VALUES(@title, @description, @authors, @image, @previewLink, @publisher, @publishedDate, @infoLink, @categories, @ratingsCount)
            """

            # Configure the query with parameters to prevent SQL injection
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("title", "STRING", new_book.title),
                    bigquery.ScalarQueryParameter("description", "STRING", str(new_book.description)),
                    bigquery.ScalarQueryParameter("authors", "STRING", ''.join(request.authors)),
                    bigquery.ScalarQueryParameter("image", "STRING", new_book.image),
                    bigquery.ScalarQueryParameter("previewLink", "STRING", new_book.previewLink),
                    bigquery.ScalarQueryParameter("publisher", "STRING", new_book.publisher),
                    bigquery.ScalarQueryParameter("publishedDate", "STRING", new_book.publisherDate),
                    bigquery.ScalarQueryParameter("infoLink", "STRING", new_book.infoLink),
                    bigquery.ScalarQueryParameter("categories", "STRING", new_book.categories),
                    bigquery.ScalarQueryParameter("ratingsCount", "INTEGER", new_book.ratingsCount),
                ]
            )

            # Execute the query
            self.client.query(query, job_config=job_config).result()  # Wait for the query to complete
            print("Passed the insert")
            BOOKS_CREATED.inc()
            return protobuffs_pb2.CreateBookResponse(msg="Success")
        
        except Exception as e:
            EXCEPTIONS_COUNT.inc()
            # Em caso de erro, imprimir o erro e retornar um status de falha
            print("Não consegui criar um livro", e)
            return protobuffs_pb2.CreateBookResponse(msg="Failed")
    
    # Decorate function with metric.
    @REQUEST_TIME.time()
    def UpdateBook(self, request, context):
        BOOKS_REQUESTS.labels(method='UpdateBook').inc()  # Increment counter for book requests
        BOOKS_UPDATED.inc()
        new_book = request
        
        query = """
        UPDATE `cloud-computing-415716.TrabalhoNuvem.books_data2`
        SET description = @description,
            authors = @authors,
            image = @image,
            previewLink = @previewLink,
            publisher = @publisher,
            publishedDate = @publishedDate,
            infoLink = @infoLink,
            categories = @categories,
            ratingsCount = @ratingsCount
        WHERE title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                    bigquery.ScalarQueryParameter("title", "STRING", new_book.title),
                    bigquery.ScalarQueryParameter("description", "STRING", str(new_book.description)),
                    bigquery.ScalarQueryParameter("authors", "STRING", ''.join(request.authors)),
                    bigquery.ScalarQueryParameter("image", "STRING", new_book.image),
                    bigquery.ScalarQueryParameter("previewLink", "STRING", new_book.previewLink),
                    bigquery.ScalarQueryParameter("publisher", "STRING", new_book.publisher),
                    bigquery.ScalarQueryParameter("publishedDate", "STRING", new_book.publisherDate),
                    bigquery.ScalarQueryParameter("infoLink", "STRING", new_book.infoLink),
                    bigquery.ScalarQueryParameter("categories", "STRING", new_book.categories),
                    bigquery.ScalarQueryParameter("ratingsCount", "INTEGER", new_book.ratingsCount),
                ]
        )
        self.client.query(query, job_config=job_config).result()
        return protobuffs_pb2.CreateBookResponse(msg="Success")
    
    # Decorate function with metric.
    @REQUEST_TIME.time()
    def DeleteBook(self, request, context):
        BOOKS_REQUESTS.labels(method='DeleteBook').inc()  # Increment counter for book requests
        BOOKS_DELETED.inc() 
        query = """
        DELETE FROM `cloud-computing-415716.TrabalhoNuvem.books_data2`
        WHERE title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("title", "STRING", request.title)
            ]
        )
        self.client.query(query, job_config=job_config).result()
        return protobuffs_pb2.CreateBookResponse(msg="Success")
    
    # Decorate function with metric.
    @REQUEST_TIME.time()
    def GetBooksByCategory(self, request, context):
        query = """
        SELECT title, description, authors, image, previewLink, publisher, publishedDate, infoLink, categories, ratingsCount
        FROM `cloud-computing-415716.TrabalhoNuvem.books_data2`
        WHERE categories LIKE @category
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("category", "STRING", '%' + request.category + '%')
            ]
        )
        query_job = self.client.query(query, job_config=job_config)
        rows = list(query_job)

        books = []
        for row in rows:
            book = protobuffs_pb2.Book(
                title=row[0],
                description=row[1],
                authors=row[2],
                image=row[3],
                previewLink=row[4],
                publisher=row[5],
                publisherDate=row[6],
                infoLink=row[7],
                categories=row[8],
                ratingsCount=row[9]
            )
            books.append(book)
        return protobuffs_pb2.BooksResponse(book=books)


    # Decorate function with metric.
    @REQUEST_TIME.time()
    def GetBooksByRandom(self, request, context):
        query = """
        SELECT title
        FROM `cloud-computing-415716.TrabalhoNuvem.books_data2`s
        ORDER BY RAND()
        LIMIT @count
        """

        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("count", "INT64", count)
            ]
        )

        query_job = self.client.query(query, job_config=job_config)
        rows = list(query_job)

        titles = [protobuffs_pb2.BookRequest(title=row[0]) for row in rows]

        return protobuffs_pb2.MultipleBooksTitlesResponse(title=titles)

def serve():
    interceptors = [ExceptionToStatusInterceptor()]
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10), interceptors=interceptors
    )
    protobuffs_pb2_grpc.add_BookServiceServicer_to_server(
        BooksService(), server
    )

    start_http_server(10000)
    server.add_insecure_port("[::]:50051")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()