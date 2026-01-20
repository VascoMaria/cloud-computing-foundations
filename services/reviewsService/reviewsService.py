from concurrent import futures
import grpc
from grpc_interceptor import ExceptionToStatusInterceptor
from grpc_interceptor.exceptions import NotFound
from datetime import datetime
from protobuffs_pb2 import (Review,ReviewResponse)
import protobuffs_pb2_grpc
from config import db
import json, os
from google.oauth2 import service_account
from prometheus_client import start_http_server, Summary, Histogram, Counter

from google.cloud import bigquery

REQUEST_COUNTER = Counter('review_requests_total', 'Total number of review requests')
SUCCESS_COUNTER = Counter('review_success_total', 'Total number of successful review operations')
FAILURE_COUNTER = Counter('review_failure_total', 'Total number of failed review operations')
REQUEST_TIME = Summary('request_review_processing_seconds', 'Time spent processing request')

class ReviewService(protobuffs_pb2_grpc.ReviewServiceServicer):
    json_string = os.environ.get('API_TOKEN')
    json_file = json.loads(json_string)
    credentials = service_account.Credentials.from_service_account_info(
    json.loads(os.environ.get("GCP_SERVICE_ACCOUNT_JSON", "{}"))
    )
    client = bigquery.Client(credentials=credentials)

    #client = bigquery.Client()

    @REQUEST_TIME.time()  
    def GetReview(self, request, context):

        print("request: ", request)
        print("context", context)

        # Prepare the SQL query to fetch the review
        DATASET = os.getenv("BQ_DATASET", "example.dataset")

        query = """
        SELECT id, title, price, User_id, profileName, review_helpfulness, review_score, review_time, review_summary, review_text
        FROM `{DATASET}`
        WHERE User_id = @User_id AND title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("User_id", "STRING", request.userId),
                bigquery.ScalarQueryParameter("Title", "STRING", request.title)
            ]
        )

        query_job = self.client.query(query, job_config=job_config)
        rows = list(query_job)  # Execute the query and fetch results

        if rows is not None:
            row = rows[0]
            # Converter a tupla em um objeto recommendations_pb2.Book usando _book_to_proto
            print("antes to book:toProto")
            price = float(row[2]) if row[2] is not None else 0.0
            score = float(row[6]) if row[6] is not None else 0.0
            print(row[7])

            proto_review =Review(
                id = int(row[0]),
                title=row[1],
                price = float(row[2]) if row[2] is not None else 0.0,
                userId=row[3],
                profileName=row[4],
                reviewhelpfulness=row[5],
                score = float(row[6]) if row[6] is not None else float(0.0),
                time=str(row[7]),
                review_summary=row[8],
                reviewText=row[9]
                        )
            SUCCESS_COUNTER.inc()
            return proto_review
        else:
            FAILURE_COUNTER.inc()
            print("No review found.")
            return protobuffs_pb2.Review()
    @REQUEST_TIME.time()
    def CreateReview(self, request, context):
        try:
            print("Request: ", request)
            print("Context: ", context)
            
            # Ensure the time is valid, converting from string to integer
            review_time = int(request.time)

            # Prepare the SQL query to insert the new review
            query = """
            INSERT INTO `cloud-computing-415716.TrabalhoNuvem.books_rating2`
            (id, title, price, User_id, profileName, review_helpfulness, review_score, review_time, review_summary, review_text)
            VALUES (@id, @title, @price, @userId, @profileName, @reviewHelpfulness, @reviewScore, @reviewTime, @reviewSummary, @reviewText)
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("id", "INT64", request.id),
                    bigquery.ScalarQueryParameter("title", "STRING", request.title),
                    bigquery.ScalarQueryParameter("price", "FLOAT64", request.price),
                    bigquery.ScalarQueryParameter("userId", "STRING", request.userId),
                    bigquery.ScalarQueryParameter("profileName", "STRING", request.profileName),
                    bigquery.ScalarQueryParameter("reviewHelpfulness", "STRING", request.reviewhelpfulness),
                    bigquery.ScalarQueryParameter("reviewScore", "FLOAT64", request.score),
                    bigquery.ScalarQueryParameter("reviewTime", "INT64", review_time),  # Convert string to int
                    bigquery.ScalarQueryParameter("reviewSummary", "STRING", request.review_summary),
                    bigquery.ScalarQueryParameter("reviewText", "STRING", request.reviewText),
                ]
            )

            # Execute the insert query
            self.client.query(query, job_config=job_config).result()
            SUCCESS_COUNTER.inc()
            print("Review created successfully.")
            return ReviewResponse(msg="Success")
        
        except Exception as e:
            FAILURE_COUNTER.inc()
            print("Error creating review:", e)
            return ReviewResponse(msg="Failed")
    
    @REQUEST_TIME.time()
    def UpdateReview(self, request, context):
        try:
            print("Request: ", request)
            print("Context: ", context)

            # Prepare the SQL query to update the review
            query = """
            UPDATE `cloud-computing-415716.TrabalhoNuvem.books_rating2`
            SET 
                review_score = @reviewScore,
                review_summary = @reviewSummary,
                review_text = @reviewText
            WHERE User_id = @userId AND title = @title
            """
            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("reviewScore", "FLOAT64", request.score),
                    bigquery.ScalarQueryParameter("reviewSummary", "STRING", request.review_summary),
                    bigquery.ScalarQueryParameter("reviewText", "STRING", request.reviewText),
                    bigquery.ScalarQueryParameter("userId", "STRING", request.userId),
                    bigquery.ScalarQueryParameter("title", "STRING", request.title)
                ]
            )

            # Execute the update query
            self.client.query(query, job_config=job_config).result()
            SUCCESS_COUNTER.inc()
            print("Review updated successfully.")
            return ReviewResponse(msg="Success")
        

        except Exception as e:
            FAILURE_COUNTER.inc()
            print("Error updating review:", e)
            return ReviewResponse(msg="Failed")

    @REQUEST_TIME.time()    
    def DeleteReview(self, request, context):

        print("Request: ", request)
        print("Request.userId: ", request.userId)
        print("Request.title: ", request.title)
        print("Context: ", context)

        # Extract userId and title from request
        user_id = request.userId
        title = request.title

        # Ensure userId and title are valid strings
        if not isinstance(user_id, str) or not isinstance(title, str):
            FAILURE_COUNTER.inc()
            raise ValueError("userId and title must be strings")

        # Prepare the SQL query to delete the review
        query = """
        DELETE FROM `cloud-computing-415716.TrabalhoNuvem.books_rating2`
        WHERE User_id = @userId AND Title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("userId", "STRING", user_id),
                bigquery.ScalarQueryParameter("title", "STRING", title)
            ]
        )

        # Execute the delete query
        self.client.query(query, job_config=job_config).result()
        SUCCESS_COUNTER.inc()
        print("Review deleted successfully.")
        return ReviewResponse(msg="Success")

def serve():
    interceptors = [ExceptionToStatusInterceptor()]
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10), interceptors=interceptors
    )
    protobuffs_pb2_grpc.add_ReviewServiceServicer_to_server(
        ReviewService(), server
    )
    start_http_server(10000)
    server.add_insecure_port("[::]:50052")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()