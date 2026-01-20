import os
from flask import Flask, jsonify
from flask import Flask, render_template
import grpc
from flask import request, redirect
import protobuffs_pb2
from protobuffs_pb2_grpc import BookServiceStub ,ReviewServiceStub, WishlistServiceStub, RecommendationsStub, UserManagementStub 
import logging
import json
from os import environ as env
from urllib.parse import quote_plus, urlencode
from authlib.integrations.flask_client import OAuth
from dotenv import find_dotenv, load_dotenv
from flask import Flask, redirect, render_template, session, url_for
import time
from functools import wraps
from google.oauth2 import service_account
import json, os

ENV_FILE = find_dotenv()
if ENV_FILE:
    load_dotenv(ENV_FILE)

logging.basicConfig(level=logging.DEBUG)

logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = env.get("APP_SECRET_KEY")

oauth = OAuth(app)
redirect_uri = env.get("AUTH_CALLBACK_URL", "http://localhost/callback")


oauth.register(
    "auth0",
    client_id=env.get("AUTH0_CLIENT_ID"),
    client_secret=env.get("AUTH0_CLIENT_SECRET"),
    client_kwargs={
        "scope": "openid profile email",
    },
    server_metadata_url=f'https://{env.get("AUTH0_DOMAIN")}/.well-known/openid-configuration'
)

frontservice_host = os.getenv("FRONTSERVICE_HOST", "localhost")


#Criação dos canais e clientes para os serviços

#Para funcar com debug

#booksService_channel = grpc.insecure_channel(f"{frontservice_host}:50051")
#reviewsService_channel = grpc.insecure_channel(f"{frontservice_host}:50052")
#userManagement_channel =  grpc.insecure_channel(f"{frontservice_host}:50053")
#wishlistService_channel = grpc.insecure_channel(f"{frontservice_host}:50054")
#recommendations_channel = grpc.insecure_channel(f"{frontservice_host}:50055")

#Para funcar com containers

booksService_channel = grpc.insecure_channel(f"booksService:50051")
reviewsService_channel = grpc.insecure_channel(f"reviewsService:50052")
userManagement_channel =  grpc.insecure_channel(f"userManagement:50053")
wishlistService_channel = grpc.insecure_channel(f"wishlistService:50054")
recommendations_channel = grpc.insecure_channel(f"recommendations:50055")


booksService_client = BookServiceStub(booksService_channel)
reviewsService_client = ReviewServiceStub(reviewsService_channel)
userManagement_client = UserManagementStub(userManagement_channel)
wishlistService_client = WishlistServiceStub(wishlistService_channel) #falta o grcp
recommendations_client = RecommendationsStub(recommendations_channel)

@app.route("/login")
def login():

    redirect_uri = env.get("AUTH_CALLBACK_URL", "http://localhost/callback")

    return oauth.auth0.authorize_redirect(
        redirect_uri=redirect_uri
    )

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            # Redirecionar para a página de login se o usuário não estiver autenticado
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def moderator_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        print("moderator required \n")
        user_info = session.get('user', {}).get('userinfo', {})
        print("User info -", user_info)

        # Lista de emails de moderadoreso   
        moderator_emails = [
            'test@test.com',
            'test2@test.com'
        ]

        # Verificar se o usuário está autenticado e se o email está na lista de moderadores
        if 'email' not in user_info or user_info['email'] not in moderator_emails or not user_info.get('email_verified', False):
            print("Usuário não autorizado")
            # Redirecionar para a página de login se o usuário não estiver autenticado ou não for moderador
            return redirect(url_for('login'))

        # Caso o email esteja na lista de moderadores, a função continua
        return f(*args, **kwargs)
    return decorated_function

@app.route("/callback", methods=["GET", "POST"])
def callback():
    token = oauth.auth0.authorize_access_token()
    session["user"] = token
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(
        "https://" + env.get("AUTH0_DOMAIN")
        + "/v2/logout?"
        + urlencode(
            {
                "returnTo": "http://localhost/callback", 
                "client_id": env.get("AUTH0_CLIENT_ID"),
            },
            quote_via=quote_plus,
        )
    )

@app.route("/")
def home():
    return render_template("homepage.html", session=session.get('user'), pretty=json.dumps(session.get('user'), indent=4))


@app.route('/book/<string:title>', methods=['GET'])
def render_get_book(title):
    with app.app_context():
    
            # Make gRPC call within the application context
            books_response = booksService_client.GetBook(
                protobuffs_pb2.Book(title=title)
            )
            if books_response.title and books_response.title != "None":
                print(books_response.description) 
                # Processar a string de autores para remover caracteres desnecessários
                # Obter a string de autores limpa
                authors_string = str(books_response.authors)
                authors_cleaned = authors_string.replace("[", "").replace("]", "").replace("'", "").replace(",", " ")
                return render_template("bookspage.html", book=books_response, authors=authors_cleaned)
            else:
                # Caso não haja resposta, imprimir uma mensagem ou tomar outra ação apropriada
                 return render_template('livro_nao_encontrado.html')

@app.route('/review/', methods=['GET'])
def render_get_review():
    return render_template('review.html')

@app.route('/review', methods=['POST'])
def process_get_review():
    with app.app_context():
            data = request.form
            userId = str(data.get('userId'))
            book_title = data.get('bookTitle')
            print("User ID:", userId)
            print("Book Title:", book_title)
            # Make gRPC call within the application context
            review_response = reviewsService_client.GetReview(
                protobuffs_pb2.Review(userId=userId,title=book_title)
            )
            if review_response.id and review_response.id != "None":
                # Processar a string de autores para remover caracteres desnecessários
                # Obter a string de autores limpa
                return render_template("getReview.html", review=review_response)
            else:
                # Caso não haja resposta, imprimir uma mensagem ou tomar outra ação apropriada
                 return render_template('Review_nao_encontrada.html')

@app.route('/review/delete', methods=['GET'])
def render_delete_review():
    return render_template('deleteReview.html')

@app.route('/review/delete', methods=['POST'])
def process_delete_review():
    try:
        # Extract data from the request
        data = request.form
        userId = str(data.get('userId'))
        book_title = str(data.get('bookTitle'))
        print("User ID:", userId)
        print("Book Title:", book_title)
        
        # Make the gRPC call to delete the review
        delete_review_response = reviewsService_client.DeleteReview(
            protobuffs_pb2.Review(userId=userId, title=book_title)
        )
        
        if delete_review_response.msg == "Success":
            print("Review deleted successfully")
            return redirect('/success/delete_review')
        else:
            print("Error deleting review")
            return redirect('/error/delete_review')
    except Exception as e:
        print("Error:", e)
        return redirect('/error/delete_review')
    
@app.route('/review/create', methods=['GET'])
def render_create_review():
    return render_template('create_review.html')

@app.route('/review/create', methods=['POST'])
def process_create_review():
    try:
        # Extrair os dados da revisão do corpo da solicitação
        data = request.form
        userId = str(data.get('id'))
        book_title = data.get('title')
        print("User ID:", userId)
        print("Book Title:", book_title)

         # Generate current time in milliseconds as an integer
        review_time = int(time.time())
        
        # Fazer a chamada gRPC para criar a revisão
        create_review_response = reviewsService_client.CreateReview(
            protobuffs_pb2.Review(
                id=int(data.get('id')),
                title=data.get('title'),
                price=float(data.get('price')),
                userId=data.get('userId'),
                profileName=data.get('profileName'),
                reviewhelpfulness=data.get('reviewHelpfulness'),
                score=float(data.get('score')),
                time=str(review_time),
                review_summary=data.get('reviewSummary'),
                reviewText=data.get('reviewText')
            )
        )
        
        if create_review_response.msg == "Success":
            print("Success")
            return redirect('/success/review')
        else:
            print("Error")
            return redirect('/error/review')
    except Exception as e:
        print("Error:", e)
        return redirect('/error/review')

@app.route('/review/update', methods=['GET'])
def render_update_review():
    return render_template('update_review.html')

@app.route('/review/update', methods=['POST'])
def process_update_review():
    try:
        # Extrair os dados da revisão do corpo da solicitação
        data = request.form
        userId = data.get('userId')
        book_title = data.get('title')
        print("User ID:", userId)
        print("Book Title:", book_title)
        
        # Fazer a chamada gRPC para atualizar a revisão
        update_review_response = reviewsService_client.UpdateReview(
            protobuffs_pb2.Review(
                userId=userId,
                title=book_title,
                score=float(data.get('score')),
                review_summary=data.get('reviewSummary'),
                reviewText=data.get('reviewText')
            )
        )
        
        if update_review_response.msg == "Success":
            print("Success")
            return redirect('/success/review')
        else:
            print("Error")
            return redirect('/error/review')
    except Exception as e:
        print("Error:", e)
        return redirect('/error/review')

@app.route('/book/create', methods=['GET'])
@moderator_required
def render_create_book():
    return render_template('create_book.html')

@app.route('/create', methods=['POST'])
def process_create_book():
    print("entrei")
    try:
        # Extrair os dados do livro do corpo da solicitação
        data = request.form
        ratings_count = float(data.get('ratingsCount'))
        
        # Fazer a chamada gRPC para criar o livro
        create_response = booksService_client.CreateBook(
            protobuffs_pb2.Book(
                title=data.get('title'),
                description=data.get('description'),
                authors=data.get('authors'),
                image=data.get('image'),
                previewLink=data.get('previewLink'),
                publisher=data.get('publisher'),
                publisherDate=data.get('publisherDate'),
                infoLink=data.get('infoLink'),
                categories=data.get('categories'),
                ratingsCount=ratings_count
            )
        )
        print(create_response.msg)
        # Verificar se a criação foi bem-sucedida
        if create_response.msg == "Success":
            # Se a criação for bem-sucedida, redirecionar para uma página de sucesso
            print("Sucess")
            return redirect('/success')
        else:
            # Se houver algum problema na criação, redirecionar para uma página de erro
            print("erro")
            return redirect('/error')
    except Exception as e:
        # Em caso de erro, imprimir o erro e redirecionar para uma página de erro
        print("Erro:", e)
        return redirect('/error')


@app.route('/book/update/<string:book_title>', methods=['GET'])
def render_update_book(book_title):
    return render_template('update_book.html', book_title=book_title)

@app.route('/update', methods=['POST'])
def process_update_book():
    print("Entre na atualização")
    
    # Extrair os dados do livro do corpo da solicitação
    data = request.form
    ratings_count = float(data.get('ratingsCount'))
    
    # Fazer a chamada gRPC para atualizar o livro
    update_response = booksService_client.UpdateBook(
        protobuffs_pb2.Book(
            title=data.get('title'),
            description=data.get('description'),
            authors=data.get('authors'),
            image=data.get('image'),
            previewLink=data.get('previewLink'),
            publisher=data.get('publisher'),
            publisherDate=data.get('publisherDate'),
            infoLink=data.get('infoLink'),
            categories=data.get('categories'),
            ratingsCount=ratings_count
        )
    )
    
    # Verificar se a atualização foi bem-sucedida
    if update_response.msg == "Success":
        # Se a atualização for bem-sucedida, redirecionar para uma página de sucesso
        print("Sucesso na atualização")
        return redirect('/success')
    else:
        # Se houver algum problema na atualização, redirecionar para uma página de erro
        print("Erro na atualização")
        return redirect('/error')


@app.route('/delete/<string:title>', methods=['GET'])
def delete_book(title):
    print("Entre no delete , TITLE",title)
    
    # Fazer a chamada gRPC para atualizar o livro
    delete_response = booksService_client.DeleteBook(
        protobuffs_pb2.Book(
            title=title
        )
    )

    print(delete_response.msg)    
    # Verificar se a atualização foi bem-sucedida
    if delete_response.msg == "Success":
        # Se a atualização for bem-sucedida, redirecionar para uma página de sucesso
        print("Sucesso na atualização")
        return redirect('/success')
    else:
        # Se houver algum problema na atualização, redirecionar para uma página de erro
        print("Erro na atualização")
        return redirect('/error')
    
@app.route('/wishlist/add', methods=['GET'])
def addToWishlist():
    print("Entroiu no add")
    return render_template('addWishList.html')


@app.route('/wishlist/add', methods=['POST'])
def add_to_wishlist(): 
    data = request.form
    user_id = data.get('user_id')
    book_title = data.get('book_title')
    
    print(user_id)
    print(book_title)
    response = wishlistService_client.AddToWishlist(protobuffs_pb2.AddToWishlistRequest(user_id=user_id, book=book_title))
    if response.message == "Failed":
        return render_template('wishlistFailed.html')
    elif response.message == "Already exist":
        return render_template('existWishlist.html')
    else:
        return render_template('sucessWishlist.html')

@app.route('/wishlist/<string:id>', methods=['GET'])
def show_wishlist(id):
    user_info = session.get('user', {}).get('userinfo', {})
    nickname = user_info.get('nickname')
    email = user_info.get('email')

    # Lista de emails de moderadores
    moderator_emails = [
        'evanevy@gmail.com',
        'diogopess@hotmail.com',
        'miguelseabra06@gmail.com',
        'henriquemscatarino27@gmail.com',
        'vascomrmaria18@gmail.com'
    ]

    # Verifica se o usuário é o dono da wishlist ou se é um moderador
    if nickname != id and email not in moderator_emails:
        # Se não for igual, redireciona para a página de login
        return redirect(url_for('login'))
    print(id)    
    response = wishlistService_client.GetWishlistByUser(protobuffs_pb2.GetWishlistByUserRequest(user_id=id))

    if response.message == "None":
       return render_template('wishlistNone.html') 
    elif response.message == "Failed":
        return render_template('wishlistFailed.html')
    else:
        books_list = response.message.split(',')
        # Renderize o template wishlist.html, passando a lista de livros como contexto
        return render_template('wishlist.html', books_list=books_list)
        

@app.route('/wishlist/remove', methods=['GET'])
def removeFromWishlist():
    return render_template('removeWishList.html')


@app.route('/wishlist/remove', methods=['POST'])
def remove_from_wishlist():
    data = request.form
    user_id = data.get('user_id')
    book_title = data.get('book_title')
    response = wishlistService_client.RemoveFromWishlist(protobuffs_pb2.RemoveFromWishlistRequest(user_id=user_id, book_id=book_title))
    if response.message == "Sucess":
        return render_template('removedwishlist.html')
    else:
        return render_template('wishlistFailed.html')


@app.route('/success/review')
def success():
    return render_template('reviewSucces.html')

@app.route('/error/review')
def erro():
    return render_template('reviewError.html')

@app.route('/success/delete_review')
def successDelete():
    return render_template('reviewSucces.html')

@app.route('/error/delete_review')
def erroDelete():
    return render_template('reviewError.html')

@app.route('/success')
def successBook():
    return render_template('livro_criado.html')

@app.route('/error')
def erroBook():
    return render_template('erro.html')

@app.route('/recommendations/<string:user_id>', methods=['GET'])
def get_recommendations(user_id):
    user_info = session.get('user', {}).get('userinfo', {})
    nickname = user_info.get('nickname')
    email = user_info.get('email')

    # Lista de emails de moderadores
    moderator_emails = [
        'test@test.com',
        'test2@test.com'
    ]

    # Verifica se o usuário é o dono da wishlist ou se é um moderador
    if nickname != user_id and email not in moderator_emails:
        # Se não for igual, redireciona para a página de login
        return redirect(url_for('login'))
    print(user_id)
    print(type(user_id))
    with app.app_context():
        try:
            print("entrei no front recommendations")
            # Make the gRPC call to get recommendations
            response = recommendations_client.GetRecommendations(protobuffs_pb2.RecommendationRequest(userid=user_id))
            print(response)
            print("passei a response")
            # Modify the return to include all book details
            recommendations_list = [{
                "title": book.title,
                "description": book.description,
                "authors": book.authors,
                "infoLink": f'/book/{book.title}'  # Generate the URL for the book details page
            } for book in response.book]
            return render_template('recommendations.html', recommendations=recommendations_list)
        except Exception as e:
            print(f"Failed to get recommendations: {str(e)}")
            return jsonify({'error': 'Failed to fetch recommendations'}), 500



@app.route('/user/', methods=['GET', 'POST'])
def render_user_search_form():
    if request.method == 'POST':
        # If form submitted, redirect to user details page with provided user ID
        
        user_id = request.form['user_id']
        return redirect(f'/user/{user_id}')
    else:
        # If GET request, render form to input user ID
        return render_template("user_search_form.html")

@app.route('/user/<string:user_id>', methods=['GET'])
def get_user_details(user_id):
    try:
        # Make gRPC call to get user by ID
        user_response = userManagement_client.GetUser(
            protobuffs_pb2.GetUserRequest(user_id=user_id)
        )
        # Check if user exists
        if user_response.id:
            # Render template with user details
            return render_template("user_details.html", user=user_response)
        else:
            # If user does not exist, render error template
            return render_template('user_not_found.html')
    except grpc.RpcError as e:
        # Handle gRPC errors
        print("Error:", e)
        return render_template('error.html')

@app.route('/user/create', methods=['GET'])
def render_create_user():
    return render_template('createUser.html')

@app.route('/user/create', methods=['POST'])
def process_create_user():
    logging.debug("Before line where error occursno @app.route /users/create no frontsrvice.py linha 383")
    # Get user data from the form
    email = request.form.get('email')
    nickname = request.form.get('nickname')
    password = request.form.get('password')

    # Generate the new user ID
    logging.debug("Before line where error occursno @app.route /users/create no frontsrvice.py linha 390")
    #new_id= "452"
    #print ("o new id é:", new_id)
    logging.debug("Before line where error occursno @app.route /users/create no frontsrvice.py linha 392")
    user1=protobuffs_pb2.User(id="new_id", email=email, nickname=nickname, password=password)
    print("passei o user")
    # Make gRPC call to create a new user
    user_response = userManagement_client.CreateUser(user1)
    
    print (user_response)
    logging.debug("After line where error occursdepois do frontservic.py")
    
    if user_response.msg == "Success":
        # If user creation is successful, render success message
        return render_template('userCreated.html')
    else:
        # If user creation fails, render failure message
        return render_template('userCreationFailed.html')

@app.route('/user/update/', methods=['GET', 'POST'])
def render_user_update_form():
    if request.method == 'POST':
        # If form submitted, redirect to update page with provided user ID
        user_id = request.form['user_id']
        return redirect(f'/user/update/{user_id}')
    else:
        # If GET request, render form to input user ID
        return render_template("user_update_form.html")

@app.route('/user/update/<string:user_id>', methods=['GET'])
def render_update_user(user_id):
    try:
        # Make gRPC call to get user information
        user_response = userManagement_client.GetUser(
            protobuffs_pb2.GetUserRequest(user_id=user_id)
        )
        if user_response.id:
            # Render template with user information
            return render_template("update_user.html", user=user_response)
        else:
            # If user not found, render appropriate template
            return render_template('user_update_not_found.html')
    except grpc.RpcError as e:
        # Handle gRPC errors
        print("Error:", e)
        return render_template('error.html')

@app.route('/userupdate', methods=['POST'])
def process_update_user():
    try:
        # Extract user data from request body
        data = request.form
        updated_user = protobuffs_pb2.User(
            id=data.get('id'),
            email=data.get('email'),
            nickname=data.get('nickname'),
            password=data.get('password')
        )
        print(data)
        print(updated_user)        
        # Make gRPC call to update user
        update_response = userManagement_client.UpdateUser(
            protobuffs_pb2.UpdateUserRequest(user=updated_user)
        )
        # Check if update was successful
        if update_response.success:
            # If successful, redirect to success page
            #return render_template('userUpdated.html') 
            user_id = request.form['id']
            return redirect(f'/user/{user_id}')
        else:
            # If there's an error, redirect to error page
            return redirect('/error')
    except grpc.RpcError as e:
        # Handle gRPC errors
        print("Error:", e)
        return render_template('error.html')

@app.route('/user/delete/', methods=['GET', 'POST'])
def render_user_delete_form():
    if request.method == 'POST':
        # If form submitted, redirect to delete page with provided user ID
        print("request dentro de @route user/delete post:", request)
        user_id = request.form['user_id']
        print("user id dentro do app route", user_id)
        return redirect(f'/user/delete/{user_id}')
    else:
        # If GET request, render form to input user ID
        return render_template("user_delete_form.html")


@app.route('/user/delete/<string:user_id>', methods=['GET','POST'])
def process_delete_user(user_id):
    if request.method == 'GET':
        request.method == 'POST'       
        
        print("entrei no /user/delete.",user_id)
        # Make gRPC call to delete user
        delete_response = userManagement_client.DeleteUser(
                protobuffs_pb2.DeleteUserRequest(user_id=user_id)
            )
            # Check if deletion was successful
        print ("este é o delete response:" ,delete_response.success)
        print("depois do delete response")
        if delete_response.success:
                # If successful, redirect to success page
            return redirect('/user/delete/success')
        else:
             # If there's an error, redirect to error page
            return redirect('/error')

@app.route('/user/delete/success')
def success_user_delete():
    return render_template('delete_success.html')


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=50000, debug=True)

