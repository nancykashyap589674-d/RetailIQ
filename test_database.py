from config import db


def test_mongodb_connection():
    """Check whether MongoDB is connected successfully."""

    result = db.command("ping")

    assert result["ok"] == 1.0


def test_products_collection_exists():
    """Check whether the products collection is available."""

    collections = db.list_collection_names()

    assert "products" in collections