import sqlalchemy
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import settings

engine=sqlalchemy.create_engine(settings.DB_URL)

session_maker = sessionmaker(bind=engine)

Base = declarative_base()


def get_db():
    db_sess = session_maker()
    try:
        yield db_sess
    finally:
        db_sess.close()








