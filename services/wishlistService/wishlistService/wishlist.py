from concurrent import futures
import grpc
from grpc_interceptor import ExceptionToStatusInterceptor
from protobuffs_pb2 import (AddToWishlistRequest, GetWishlistByUserRequest, WishlistResponse)
import protobuffs_pb2_grpc
from google.cloud import bigquery
from prometheus_client import start_http_server, Summary, Histogram, Counter
import logging
from google.oauth2 import service_account
import json, os


# Define Prometheus metrics
REQUEST_COUNTER = Counter('wishlist_requests_total', 'Total number of wishlist requests')
SUCCESS_COUNTER = Counter('wishlist_success_total', 'Total number of successful wishlist operations')
FAILURE_COUNTER = Counter('wishlist_failure_total', 'Total number of failed wishlist operations')
REQUEST_TIME = Summary('request_book_processing_seconds', 'Time spent processing request')

class WishlistService(protobuffs_pb2_grpc.WishlistServiceServicer):
    json_string = os.environ.get('API_TOKEN')
    json_file = json.loads(json_string)
    credentials = service_account.Credentials.from_service_account_info(
    json.loads(os.environ.get("GCP_SERVICE_ACCOUNT_JSON", "{}"))
    )
    client = bigquery.Client(credentials=credentials)


    @REQUEST_TIME.time()
    def AddToWishlist(self, request, context):
        # Increment request counter
        REQUEST_COUNTER.inc()

        try:
            
            query = """
            SELECT books FROM `cloud-computing-415716.TrabalhoNuvem.wishlist`
            WHERE user_id = @user_id
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id)
                ]
            )
            query_job = self.client.query(query, job_config=job_config)
            rows = list(query_job)

            if rows:
                existing_books = rows[0]['books'].split(',')

                if request.book not in existing_books:
                    existing_books.append(request.book)
                    books_string = ','.join(existing_books)

                    update_query = """
                    UPDATE `cloud-computing-415716.TrabalhoNuvem.wishlist`
                    SET books = @books_string
                    WHERE user_id = @user_id
                    """
                    update_job_config = bigquery.QueryJobConfig(
                        query_parameters=[
                            bigquery.ScalarQueryParameter("books_string", "STRING", books_string),
                            bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id)
                        ]
                    )
                    self.client.query(update_query, job_config=update_job_config).result()
                else:
                    SUCCESS_COUNTER.inc()
                    return WishlistResponse(message="Already exist")
            else:
                insert_query = """
                INSERT INTO `cloud-computing-415716.TrabalhoNuvem.wishlist` (user_id, books)
                VALUES (@user_id, @books)
                """
                insert_job_config = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id),
                        bigquery.ScalarQueryParameter("books", "STRING", request.book)
                    ]
                )
                self.client.query(insert_query, job_config=insert_job_config).result()

            # Increment success counter
            SUCCESS_COUNTER.inc()

            return WishlistResponse(message="Success")

        except Exception as e:
            # Increment failure counter
            FAILURE_COUNTER.inc()
            print("Erro ao add na wish:", e)
            return WishlistResponse(message="Failed")

    @REQUEST_TIME.time()
    def GetWishlistByUser(self, request, context):
        # Increment request counter
        REQUEST_COUNTER.inc()
        try:
            

            query = """
            SELECT books FROM `cloud-computing-415716.TrabalhoNuvem.wishlist`
            WHERE user_id = @user_id
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id)
                ]
            )
            query_job = self.client.query(query, job_config=job_config)
            rows = list(query_job)

            if rows:
                books_list = rows[0]['books'].split(',')
                books_string = ','.join(books_list)
                SUCCESS_COUNTER.inc()
                return WishlistResponse(message=books_string)
            else:
                SUCCESS_COUNTER.inc()
                return WishlistResponse(message="None")

        except Exception as e:
            # Increment failure counter
            FAILURE_COUNTER.inc()
            print("Erro ao get na wish:", e)
            return WishlistResponse(message="Failed")

    @REQUEST_TIME.time()
    def RemoveFromWishlist(self, request, context):
        # Increment request counter
        REQUEST_COUNTER.inc()
        try:
            

            query = """
            SELECT books FROM `cloud-computing-415716.TrabalhoNuvem.wishlist`
            WHERE user_id = @user_id
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id)
                ]
            )
            query_job = self.client.query(query, job_config=job_config)
            rows = list(query_job)

            if rows:
                books_list = rows[0]['books'].split(',')
                if request.book_id in books_list:
                    books_list.remove(request.book_id)
                    books_string = ','.join(books_list)

                    update_query = """
                    UPDATE `cloud-computing-415716.TrabalhoNuvem.wishlist`
                    SET books = @books_string
                    WHERE user_id = @user_id
                    """
                    update_job_config = bigquery.QueryJobConfig(
                        query_parameters=[
                            bigquery.ScalarQueryParameter("books_string", "STRING", books_string),
                            bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id)
                        ]
                    )
                    self.client.query(update_query, job_config=update_job_config).result()
                    # Increment success counter
                    SUCCESS_COUNTER.inc()
                    return WishlistResponse(message="Success")
                else:
                    # Increment failure counter
                    FAILURE_COUNTER.inc()
                    return WishlistResponse(message="Error")
            else:
                # Increment failure counter
                FAILURE_COUNTER.inc()
                return WishlistResponse(message="Error")
        except Exception as e:
            # Increment failure counter
            FAILURE_COUNTER.inc()
            print("Erro ao remover da wish:", e)
            return WishlistResponse(message="Falha ao remover o livro da wishlist.")

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    protobuffs_pb2_grpc.add_WishlistServiceServicer_to_server(WishlistService(), server)
    start_http_server(10000)  # Start Prometheus HTTP server for metrics
    server.add_insecure_port('[::]:50054')
    server.start()
    
    server.wait_for_termination()
    

if __name__ == '__main__':
    serve()