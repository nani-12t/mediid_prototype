"""Fail before importing the app unless pytest targets its dedicated database."""
import os

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


load_dotenv()
test_database_url = os.getenv("TEST_DATABASE_URL", "")
if not test_database_url or make_url(test_database_url).database != "mediid_prototype_test":
    raise RuntimeError("TEST_DATABASE_URL must target mediid_prototype_test")
os.environ["DATABASE_URL"] = test_database_url
