import unittest
import grpc
import protobuffs_pb2
from protobuffs_pb2_grpc import ReviewServiceStub
from google.cloud import bigquery
import json
import os
import time

# Importe o módulo que contém a lógica do seu front service

frontservice_host = os.getenv("FRONTSERVICE_HOST", "localhost")
reviewsService_channel = grpc.insecure_channel(f"{frontservice_host}:50052")
reviewsService_client = ReviewServiceStub(reviewsService_channel)

class TestReviewService(unittest.TestCase):
    def setUp(self):
        # Configurar o cliente BigQuery
        self.client = bigquery.Client()

    def test_create_review(self):
        # Teste para criar uma review
        review_time = int(time.time())
        response = reviewsService_client.CreateReview(
            protobuffs_pb2.Review(
                id=int(123),
                title="Test Book",
                price=float(9.99),
                userId="user123",
                profileName="Test User",
                reviewhelpfulness="55",
                score=float(4.5),
                time= str(review_time),
                review_summary="Great book",
                reviewText="I really enjoyed reading this book."
            )
        )

        self.assertEqual(response.msg, "Success")

        # Verificar se a review foi adicionada corretamente
        added_review = self.get_review_from_bigquery("user123", "Test Book")
        self.assertIsNotNone(added_review)
        self.assertEqual(added_review['userId'], "user123")
        self.assertEqual(added_review['title'], "Test Book")
        self.assertEqual(added_review['score'], 4.5)

    def test_delete_review(self):
        # Teste para excluir uma review
        userId="user123",
        book_title="Test Book"
        # Excluir a review usando o serviço de reviews
        delete_review_response = reviewsService_client.DeleteReview(
            protobuffs_pb2.Review(userId="user123", title="Test Book")
        )
        self.assertEqual(delete_review_response.msg, "Success")

        # Verificar se a review foi excluída corretamente
        deleted_review = self.get_review_from_bigquery("user123", "Test Book")
        self.assertIsNone(deleted_review)
    

    def get_review_from_bigquery(self, user_id, title):
        # Método auxiliar para obter uma review do BigQuery
        query = """
        SELECT id, title, price, User_id, profileName, review_helpfulness, review_score, review_time, review_summary, review_text
        FROM `cloud-computing-415716.TrabalhoNuvem.books_rating2`
        WHERE User_id = @User_id AND title = @title
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("User_id", "STRING", user_id),
                bigquery.ScalarQueryParameter("title", "STRING", title)
            ]
        )

        query_job = self.client.query(query, job_config=job_config)
        rows = list(query_job)  # Wait for the query to complete.
        if not rows:
            return None
        row = rows[0]
        review = {
            'id': row[0],
            'title': row[1],
            'price': row[2],
            'userId': row[3],
            'profileName': row[4],
            'review_helpfulness': row[5],
            'score': row[6],
            'time': row[7],
            'review_summary': row[8],
            'review_text': row[9]
        }
        return review

if __name__ == '__main__':
    unittest.main()
