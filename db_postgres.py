from sqlalchemy import create_engine

DATABASE_URL = "postgresql://postgres:Lenovo@localhost:5432/Capstone"

engine = create_engine(DATABASE_URL)
