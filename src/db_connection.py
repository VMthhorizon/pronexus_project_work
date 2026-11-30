from sqlalchemy import text, create_engine
from dotenv import load_dotenv
import os

load_dotenv()


def connect_db():
    connection_url = f"postgresql+psycopg2://{os.getenv("DB_USER")}:{os.getenv("DB_PASSWORD")}@{os.getenv("DB_HOST")}:{os.getenv("DB_PORT")}/{os.getenv("DB_NAME")}"
    return create_engine(connection_url)
