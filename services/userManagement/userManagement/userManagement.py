from concurrent import futures
import grpc
from grpc_interceptor import ExceptionToStatusInterceptor
from grpc_interceptor.exceptions import NotFound
from datetime import datetime
import os
from google.cloud import bigquery
import random
from prometheus_client import start_http_server, Summary, Histogram, Counter
from protobuffs_pb2 import (User, Users, GetUserRequest, CreateUserRequest, CreateUserResponse, DeleteUserRequest, DeleteUserResponse, UpdateUserRequest, UpdateUserResponse)
import protobuffs_pb2_grpc
from google.oauth2 import service_account
import json, os

import logging
logging.basicConfig(level=logging.DEBUG)

REQUEST_COUNTER = Counter('users_requests_total', 'Total number of requests to the gRPC server')
SUCCESS_COUNTER = Counter('users_success_total', 'Total number of successful operations')
FAILURE_COUNTER = Counter('users_failure_total', 'Total number of failed operations')
REQUEST_TIME = Summary('request_users_processing_seconds', 'Time spent processing request')

class UserManagement(protobuffs_pb2_grpc.UserManagementServicer):
    json_string = os.environ.get('API_TOKEN')
    json_file = json.loads(json_string)
    credentials = service_account.Credentials.from_service_account_info(
    json.loads(os.environ.get("GCP_SERVICE_ACCOUNT_JSON", "{}"))
    )
    client = bigquery.Client(credentials=credentials)

    
    #@REQUEST_Time.time()
    def GetUser(self, request, context):
        REQUEST_COUNTER.inc()
        print("Request: ", request)
        print("Context: ", context)
        BQ_DATASET = os.getenv("BQ_DATASET", "example.dataset")

        # Prepare the SQL query to fetch the user
        query = """
        SELECT id, email, nickname, password
        FROM `{BQ_DATASET}.users`
        WHERE id = @user_id
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("user_id", "STRING", request.user_id)
            ]
        )

        try:
            query_job = self.client.query(query, job_config=job_config)
            rows = list(query_job)  # Execute the query and fetch results

            if rows:
                row = rows[0]
                user = User(
                    id=row[0],
                    email=row[1],
                    nickname=row[2],
                    password=row[3]
                )
                SUCCESS_COUNTER.inc()
                return user
            else:
                FAILURE_COUNTER.inc()
                # If user not found, return an empty User object
                return User()

        except Exception as e:
            FAILURE_COUNTER.inc()
            print("Error retrieving user:", e)
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details('Failed to retrieve user.')
            return User()
    #@REQUEST_Time.time()
    def CreateUser(self, request, context):
        REQUEST_COUNTER.inc()
        logging.debug("Before line where error occurs in create users, no usermanagement.py")
        new_user = request            
        print(request)

        # Generate a random user ID
        new_id = random.randint(0, 1000)

        # Define the SQL query for inserting data
        query = """
        INSERT INTO `cloud-computing-415716.TrabalhoNuvem.users`
        (id, email, nickname, password)
        VALUES(@id, @user_email, @nickname, @password)
        """
        # Configure the query with parameters to prevent SQL injection
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("id", "STRING", str(new_id)),
                bigquery.ScalarQueryParameter("user_email", "STRING", new_user.email),
                bigquery.ScalarQueryParameter("nickname", "STRING", new_user.nickname),
                bigquery.ScalarQueryParameter("password", "STRING", new_user.password)
            ]
        )

        try:
            # Execute the query
            self.client.query(query, job_config=job_config).result()  # Wait for the query to complete
            print("Passed the insert")
            SUCCESS_COUNTER.inc()
            return CreateUserResponse(msg="Success")

        except Exception as e:
            FAILURE_COUNTER.inc()
            # Em caso de erro, imprimir o erro e retornar um status de falha
            print("Error creating user:", e)
            return CreateUserResponse(msg="Failed")      
    #@REQUEST_Time.time()
    def UpdateUser(self, request, context):
        REQUEST_COUNTER.inc()
        print("entrei no updateUser")        
        
        updated_user = request.user

        # Prepare the SQL query to update the user
        query = """
        UPDATE `cloud-computing-415716.TrabalhoNuvem.users`
        SET email = @user_email, nickname = @nickname, password = @password
        WHERE id = @id
        """
        # Configure the query with parameters to prevent SQL injection
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("user_email", "STRING", updated_user.email),
                bigquery.ScalarQueryParameter("nickname", "STRING", updated_user.nickname),
                bigquery.ScalarQueryParameter("password", "STRING", updated_user.password),
                bigquery.ScalarQueryParameter("id", "STRING", updated_user.id)
            ]
        )

        try:
            # Execute the query
            self.client.query(query, job_config=job_config).result()  # Wait for the query to complete
            print("User updated successfully.")
            SUCCESS_COUNTER.inc()
            return UpdateUserResponse(success=True)

        except Exception as e:
            print("Error updating user:", e)
            FAILURE_COUNTER.inc()
            return UpdateUserResponse(success=False)

    #@REQUEST_Time.time()             
    def DeleteUser(self, request, context):
        REQUEST_COUNTER.inc()
        print("entrei no deleteuser")
        print("o request é:", request)

        user_id = request.user_id

        print("o user id é:", user_id)
        print("Inside delete user:", user_id)

        # Prepare the SQL query to delete the user
        query = """
        DELETE FROM `cloud-computing-415716.TrabalhoNuvem.users`
        WHERE id = @user_id
        """
        # Configure the query with parameters to prevent SQL injection
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("user_id", "STRING", user_id)
            ]
        )

        try:
            # Execute the query
            self.client.query(query, job_config=job_config).result()  # Wait for the query to complete
            print("User deleted successfully.")
            SUCCESS_COUNTER.inc()
            return DeleteUserResponse(success=True)

        except Exception as e:
            print("Error deleting user:", e)
            FAILURE_COUNTER.inc()
            return DeleteUserResponse(success=False)

def serve():
    interceptors = [ExceptionToStatusInterceptor()]
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10), interceptors=interceptors 
    )
    protobuffs_pb2_grpc.add_UserManagementServicer_to_server(
        UserManagement(), server)
    #start_http_server(10000)
    server.add_insecure_port("[::]:50053")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
