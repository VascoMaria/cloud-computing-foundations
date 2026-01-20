import os
import json
from google.cloud import bigquery, storage
import pandas as pd
import matplotlib.pyplot as plt

# Set up BigQuery client
client = bigquery.Client()

# Define the query to retrieve data from books_search table
query = """
SELECT title, queried_at
FROM `cloud-computing-415716.TrabalhoNuvem.books_search`
"""

# Execute the query
query_job = client.query(query)
df = query_job.to_dataframe()

# Convert the queried_at column to datetime
df['queried_at'] = pd.to_datetime(df['queried_at'])

# Extract date and hour for analysis
df['date'] = df['queried_at'].dt.date
df['hour'] = df['queried_at'].dt.hour

# Group by title and count the number of queries per book
book_query_counts = df.groupby('title').size().reset_index(name='count')
book_query_counts = book_query_counts.sort_values(by='count', ascending=False)

# Print the most queried books
print("Most Queried Books:")
print(book_query_counts.head())

# Plot the number of queries per book
plt.figure(figsize=(10, 6))
plt.bar(book_query_counts['title'][:10], book_query_counts['count'][:10], color='skyblue')
plt.xlabel('Book Title')
plt.ylabel('Number of Queries')
plt.title('Top 10 Most Searched Books')
plt.xticks(rotation=90)
plt.tight_layout()
top_books_plot = 'top_books.png'
plt.savefig(top_books_plot)
plt.close()

# Group by date and count the number of queries per day
daily_queries = df.groupby('date').size().reset_index(name='count')

# Print the number of queries per day
print("Number of Queries per Day:")
print(daily_queries)

# Plot the number of queries per day
plt.figure(figsize=(10, 6))
plt.plot(daily_queries['date'], daily_queries['count'], marker='o', color='b')
plt.xlabel('Date')
plt.ylabel('Number of Queries')
plt.title('Number of Queries per Day')
plt.xticks(rotation=45)
plt.tight_layout()
daily_queries_plot = 'daily_queries.png'
plt.savefig(daily_queries_plot)
plt.close()

# Function to upload file to Google Cloud Storage
def upload_to_gcs(bucket_name, source_file_name, destination_blob_name):
    """Uploads a file to the bucket."""
    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(destination_blob_name)
    blob.upload_from_filename(source_file_name)
    print(f"File {source_file_name} uploaded to {destination_blob_name}.")

# Specify your bucket name
bucket_name = 'nuvemfinal'

# Upload the plots to GCS
upload_to_gcs(bucket_name, top_books_plot, top_books_plot)
upload_to_gcs(bucket_name, daily_queries_plot, daily_queries_plot)

# Cleanup local files
os.remove(top_books_plot)
os.remove(daily_queries_plot)
