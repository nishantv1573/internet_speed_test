import os

class ProductionConfig:
    DEBUG = False
    SECRET_KEY = os.getenv("SECRET_KEY", "prod_secret")
    # Always use the Railway external DB URL
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_PUBLIC_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
