"""第一关参考答案。check.py 全部通过之后再打开，和你的写法逐行对比。"""
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI(title="practice 01_params")


@app.get("/products")
def list_products(min_price: Annotated[float, Query(ge=0)]):
    return {"min_price": min_price}


@app.get("/products/{product_id}")
def get_product(product_id: Annotated[int, Path(ge=1, le=9999)]):
    return {"product_id": product_id}


@app.get("/products/search/{keyword}")
def search_products(keyword: Annotated[str, Path(min_length=1, max_length=20)]):
    return {"keyword": keyword}


# 可选参数 = 给一个默认值。传了就用传的值，没传就用默认值，并且仍然会校验范围。
@app.get("/orders")
def list_orders(limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"limit": limit}


# 路径参数和查询参数可以混用：类型里带 Path 的是路径参数，带 Query 的是查询参数。
# 可选的 str 要写成 str | None，因为"没传"时它的值是 None。
@app.get("/users/{user_id}/items")
def list_user_items(user_id: Annotated[int, Path(ge=1)], tag: Annotated[str | None, Query()] = None):
    return {"user_id": user_id, "tag": tag}
