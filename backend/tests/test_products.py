import io
import os
import tempfile

from fastapi.testclient import TestClient

from app.main import create_app
from app.config import get_settings


def make_client(tmp_path):
    os.environ["PRODUCTS_DB_URL"] = f"sqlite:///{tmp_path}/test_products.db"
    get_settings.cache_clear()
    app = create_app()
    return TestClient(app)


def test_csv_upload_and_list():
    with tempfile.TemporaryDirectory() as tmp:
        client = make_client(tmp)
        csv_data = """product_id,title,category,brand,price,rating,keywords
1,Keyboard Pro,Electronics > Accessories,KeyCorp,49.99,4.6,keyboard,mechanical
2,Wireless Mouse,Electronics > Accessories,MouseCo,19.99,4.4,mouse,wireless
3,,Electronics > Accessories,BrandX,9.99,4.0,missing title
"""
        response = client.post(
            "/api/products/upload-csv",
            files={"file": ("products.csv", csv_data, "text/csv")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["inserted"] == 2
        assert data["skipped"] == 1

        list_response = client.get("/api/products?page=1&page_size=2")
        assert list_response.status_code == 200
        payload = list_response.json()
        assert payload["total"] == 2
        assert len(payload["items"]) == 2


def test_search_ranking_and_suggestions():
    with tempfile.TemporaryDirectory() as tmp:
        client = make_client(tmp)
        csv_data = """product_id,title,category,brand,price,rating,keywords
1,Keyboard Pro,Electronics > Accessories,KeyCorp,49.99,4.6,keyboard,mechanical
2,Wireless Mouse,Electronics > Accessories,MouseCo,19.99,4.4,mouse,wireless
3,HDMI Cable,Electronics > Accessories,CableCo,9.99,4.2,hdmi,cable
4,Laptop Bag,Bags > Laptop,CarryCo,29.99,4.5,laptop,bag
"""
        client.post(
            "/api/products/upload-csv",
            files={"file": ("products.csv", csv_data, "text/csv")},
        )

        search_response = client.get("/api/products/search?q=keyboard&page=1&page_size=5")
        assert search_response.status_code == 200
        items = search_response.json()["items"]
        assert items[0]["title"].lower().startswith("keyboard")

        also_bought = client.get("/api/products/also-bought?q=keyboard")
        assert also_bought.status_code == 200
        suggestions = also_bought.json()
        assert len(suggestions) > 0


def test_copurchase_upload(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        client = make_client(tmp)
        csv_data = """product_id,title,category,brand,price,rating,keywords
1,Keyboard Pro,Electronics > Accessories,KeyCorp,49.99,4.6,keyboard,mechanical
2,Wireless Mouse,Electronics > Accessories,MouseCo,19.99,4.4,mouse,wireless
"""
        client.post(
            "/api/products/upload-csv",
            files={"file": ("products.csv", csv_data, "text/csv")},
        )

        copurchase_csv = """product_id,co_product_id,count
1,2,3
"""
        import app.main as main_module
        monkeypatch.setattr(main_module, "build_product_neighbors", lambda co_map: 0)

        response = client.post(
            "/api/products/upload-copurchases",
            files={"file": ("copurchase.csv", copurchase_csv, "text/csv")},
        )
        assert response.status_code == 200
