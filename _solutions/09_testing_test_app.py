"""第 9 关参考答案：给定的 app.py 写测试。check.py 全部通过之后再打开对比。"""
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_列表接口返回列表():
    response = client.get("/items")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


def test_查存在的商品():
    response = client.get("/items/1")
    assert response.status_code == 200
    assert response.json()["name"] == "苹果"


def test_查不存在的商品返回404():
    response = client.get("/items/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "商品不存在"}


def test_创建商品返回201():
    response = client.post("/items", json={"name": "测试商品", "price": 9.9})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "测试商品"
    assert isinstance(body["id"], int)
    # 清理，不影响其他测试
    client.delete(f"/items/{body['id']}")


def test_创建商品价格非法返回422():
    response = client.post("/items", json={"name": "便宜货", "price": -1})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "price"]


def test_删除商品返回204且再查404():
    # 先创建一个专属商品再删它，避免依赖固定数据的顺序
    created = client.post("/items", json={"name": "待删除", "price": 1.0}).json()
    item_id = created["id"]

    response = client.delete(f"/items/{item_id}")
    assert response.status_code == 204
    assert response.content == b""          # 204 没有响应体

    assert client.get(f"/items/{item_id}").status_code == 404
