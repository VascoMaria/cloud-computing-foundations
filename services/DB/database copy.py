import pandas as pd
import sqlite3

#Descomentar caso seja a primeira vez a criar a bd 

# Carregar os dados CSV
book_data = pd.read_csv('books_data2.csv')
books_rating = pd.read_csv('Books_rating2.csv')

# Conectar ao banco de dados SQLite
conn = sqlite3.connect('books.db')

# Salvar os dados dos DataFrames como tabelas no banco de dados SQLite
book_data.to_sql('books_data', conn, index=False, if_exists='replace')
books_rating.to_sql('books_rating', conn, index=False, if_exists='replace')




"""
"""
cursor = conn.cursor()
# Executar a query
cursor.execute("SELECT * FROM books_data WHERE title = 'lol'")

# Obter os resultados
results = cursor.fetchall()


# Exibir os resultados
for row in results:
    print(row)

# Fechar a conexão com o banco de dados
conn.close()

