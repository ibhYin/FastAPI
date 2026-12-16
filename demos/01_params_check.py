from fastapi.testclient import TestClient
from main import app


if __name__ == "__main__":
    with TestClient(app) as client:
        response = client.get("/users?age=18")
        assert response.status_code == 200, response.text
        assert response.json() == {"age": 18}, response.text

        response = client.get("/users?age=0")
        assert response.status_code == 200, response.text

        for url in ("/users?age=abc", "/users?age=-1", "/users"):
            response = client.get(url)
            assert response.status_code == 422, (url, response.text)
            assert response.json()["detail"][0]["loc"] == ["query", "age"], response.text

        for category_id in (1, 100):
            response = client.get(f"/news/categories/id/{category_id}")
            assert response.status_code == 200, response.text
            assert response.json() == {"category_id": category_id}, response.text

        for category_name in ("体育", "abcdefghij"):
            response = client.get(f"/news/categories/name/{category_name}")
            assert response.status_code == 200, response.text
            assert response.json() == {"category_name": category_name}, response.text

        for kind, parameter, values in (
            ("id", "category_id", ("0", "101", "abc")),
            ("name", "category_name", ("体", "abcdefghijk")),
        ):
            for value in values:
                url = f"/news/categories/{kind}/{value}"
                response = client.get(url)
                assert response.status_code == 422, (url, response.text)
                assert response.json()["detail"][0]["loc"] == ["path", parameter], response.text

    print("检查通过：查询参数、分类 ID 范围和分类名称长度。")
