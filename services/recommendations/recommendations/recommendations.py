from concurrent import futures
import grpc
from grpc_interceptor import ExceptionToStatusInterceptor
from protobuffs_pb2 import RecommendationRequest, BooksResponse, Book
import protobuffs_pb2_grpc
import logging
from pyspark.sql import SparkSession
from pyspark.ml.recommendation import ALSModel
from pyspark.ml.feature import StringIndexer
from pyspark.sql.functions import col
from pyspark.sql import functions as F
import time
from threading import Thread
import os

recommendations_host = os.getenv("RECOMMENDATIONS_HOST", "localhost")

# Set Google Cloud credentials (FLASK)
#os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = '/home/evanevy/CloudComputing/Projeto/spark/service-account-file.json'

# Set Spark home and update PATH (FLASK)
#os.environ['SPARK_HOME'] = '/home/evanevy/CloudComputing/Projeto/spark/spark_home/spark-3.5.1-bin-hadoop3'
#os.environ['PATH'] += f":{os.environ['SPARK_HOME']}/bin"

# Use environment variables for paths (CONTAINER)
spark_home = os.getenv('SPARK_HOME', '/AmazonBooks/spark_home/spark-3.5.1-bin-hadoop3')
credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS', '/AmazonBooks/recommendations/service-account-file.json')

# Set Spark home and update PATH (CONTAINER)
os.environ['SPARK_HOME'] = spark_home
os.environ['PATH'] += f":{spark_home}/bin"

# Set Google Cloud credentials (CONTAINER)
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path


class Recommendations(protobuffs_pb2_grpc.RecommendationsServicer):
    # PARA FUNCAR EM FLASK
    #.config("spark.hadoop.google.cloud.auth.service.account.json.keyfile", "/home/evanevy/CloudComputing/Projeto/spark/service-account-file.json") \
    #.config("spark.driver.extraClassPath", "/home/evanevy/CloudComputing/Projeto/spark/spark_home/gcs-connector-hadoop3-latest.jar") \
    #.config("spark.executor.extraClassPath", "/home/evanevy/CloudComputing/Projeto/spark/spark_home/gcs-connector-hadoop3-latest.jar") \
    #.config("spark.hadoop.google.cloud.auth.service.account.json.keyfile", "/AmazonBooks/recommendations/service-account-file.json") \
    def __init__(self):
        self.spark = SparkSession.builder \
            .appName("BookRecommendationApp") \
            .config("spark.hadoop.fs.gs.impl", "com.google.cloud.hadoop.fs.gcs.GoogleHadoopFileSystem") \
            .config("spark.driver.extraClassPath", "/AmazonBooks/spark_home/gcs-connector-hadoop3-latest.jar") \
            .config("spark.executor.extraClassPath", "/AmazonBooks/spark_home/gcs-connector-hadoop3-latest.jar") \
            .getOrCreate()


        # Initialize with an empty model and combined data
        self.model = None
        self.combined_spark_df = None

        # Load the initial model and combined data
        self.load_model_and_data()
        print("passei o self.model")
        # Start a daemon thread to periodically check for model updates
        self.model_updater_thread = Thread(target=self.check_for_model_updates)
        self.model_updater_thread.daemon = True
        self.model_updater_thread.start()
        print("terminei o contrutor")
    def load_model_and_data(self):
        try:
            # Load ALS model from Google Cloud Storage
            model_path = "gs://nuvemfinal/als_model"  # Update with your actual GCS path
            self.model = ALSModel.load(model_path)

            # Load combined data from Google Cloud Storage
            combined_data_path = "gs://nuvemfinal/combined_data_parquet/"  # Update with your actual GCS path
            self.combined_spark_df = self.spark.read.parquet(combined_data_path)

            indexer_user = StringIndexer(inputCol="user_id", outputCol="userId_indexed", handleInvalid="skip")
            self.combined_spark_df = indexer_user.fit(self.combined_spark_df).transform(self.combined_spark_df)

        
            indexer_book = StringIndexer(inputCol="bookId", outputCol="bookId_indexed", handleInvalid="skip")
            self.combined_spark_df = indexer_book.fit(self.combined_spark_df).transform(self.combined_spark_df)

            logging.info("Model and combined data loaded successfully.")

            self.combined_spark_df.show()
        
        except Exception as e:
            logging.error(f"Failed to load model and data: {e}")
            raise

    def check_for_model_updates(self):
        while True:
            # Check for model updates every 24 hours (adjust interval as needed)
            time.sleep(24 * 60 * 60)
            # Reload the model if an updated version is available
            updated_model = ALSModel.load("gs://nuvemfinal/als_model")  # Update with your actual GCS path
            if updated_model.version != self.model.version:
                self.model = updated_model
                logging.info("Model updated.")

    def GetRecommendations(self, request, context):
        print("entrei no recommendations")
        try:
            user_id = request.userid

            # Apply the model to the combined data to get predictions
            predictions_df = self.model.transform(self.combined_spark_df)

            # Show predictions schema and sample data for debugging
            predictions_df.printSchema()
            predictions_df.show()

            # Filter the predictions for the specified user
            user_predictions = predictions_df.filter(predictions_df.user_id == user_id)

            # Show filtered predictions for debugging
            print("user predictions")
            user_predictions.show()

            # Remove duplicate book titles from predictions
            unique_predictions = user_predictions.dropDuplicates(['title'])
            unique_predictions.show()

            # Sort the predictions by the prediction score in descending order and select the top 3
            top_recommendations = unique_predictions.orderBy(F.col("prediction").desc()).limit(3)
            top_recommendations.show()

            # Collect the results
            recommendations = top_recommendations.collect()

            # Prepare the response in the format expected by gRPC
            books = []
            for row in recommendations:
                books.append(Book(title=row['title']))  # Assuming 'title' is the field in your combined data

            # Return the BooksResponse with recommended books
            return BooksResponse(book=books)

        except Exception as e:
            logging.error(f"Failed to get recommendations: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Failed to get recommendations: {e}")
            return BooksResponse()
 

def serve():
    interceptors = [ExceptionToStatusInterceptor()]
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10), interceptors=interceptors
    )
    protobuffs_pb2_grpc.add_RecommendationsServicer_to_server(
        Recommendations(), server
    )

    server.add_insecure_port("[::]:50055")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
