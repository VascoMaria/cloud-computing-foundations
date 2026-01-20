from datetime import datetime

from config import db, ma



class Book(db.Model):
    __tablename__ = "books_data"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), unique=True, name="Title")
    description = db.Column(db.Text, name="description")
    authors = db.Column(db.String(255), name="authors")
    image = db.Column(db.String(255), name="image")
    previewLink = db.Column(db.String(255), name="previewLink")
    publisher = db.Column(db.String(255), name="publisher")
    publishedDate = db.Column(db.String, name="publishedDate")
    infoLink = db.Column(db.String(255), name="infoLink")
    categories = db.Column(db.String(255), name="categories")
    ratingsCount = db.Column(db.Integer, name="ratingsCount")

    timestamp = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Review(db.Model):
    __tablename__ = "books_rating"
    id = db.Column(db.Integer, primary_key=True, name="Id")
    title = db.Column(db.String(255), name="Title")
    price = db.Column(db.Float, name="Price")
    userId = db.Column(db.Integer, db.ForeignKey('users.id'), name="User_id")
    profileName = db.Column(db.String(255), name="profileName")
    helpfulness = db.Column(db.String(255), name="review/helpfulness")
    score = db.Column(db.Float, name="review/score")
    time = db.Column(db.DateTime, name="review/time")
    reviewSummary = db.Column(db.String(255), name="review/summary")
    reviewText = db.Column(db.Text, name="review/text")

    timestamp = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class BookSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Book
        load_instance = True
        sqla_session = db.session


class ReviewSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Review
        load_instance = True
        sqla_session = db.session


book_schema = BookSchema()
books_schema = BookSchema(many=True)
review_schema = ReviewSchema()
reviews_schema = ReviewSchema(many=True)
