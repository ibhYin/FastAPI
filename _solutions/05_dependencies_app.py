"""第 5 关参考答案。check.py 全部通过之后再打开，和你的写法逐行对比。"""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query

app = FastAPI(title="practice 05_dependencies")

PRODUCTS = [f"商品{i}" for i in range(1, 26)]
ORDERS = [f"订单{i}" for i in range(1, 13)]
TOKEN = "secret123"


# 依赖就是一个普通函数：它的参数同样会被 FastAPI 当成查询参数来解析和校验。
# 返回值会原样交给路由函数。
def pagination(page: Annotated[int, Query(ge=1)] = 1, size: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"page": page, "size": size, "skip": (page - 1) * size}


@app.get("/products")
def list_products(p: Annotated[dict, Depends(pagination)]):
    return {"page": p["page"], "size": p["size"], "items": PRODUCTS[p["skip"]:p["skip"] + p["size"]]}


# 第二个接口复用同一个依赖，参数不用再写一遍。
@app.get("/orders")
def list_orders(p: Annotated[dict, Depends(pagination)]):
    return {"page": p["page"], "size": p["size"], "orders": ORDERS[p["skip"]:p["skip"] + p["size"]]}


# 只负责校验、不需要返回值的依赖：不合格就 raise，合格就自然放行。
def verify_token(token: str | None = None):
    if token != TOKEN:
        raise HTTPException(status_code=401, detail="无效的令牌")


@app.get("/me")
def get_me(_: Annotated[None, Depends(verify_token)]):
    return {"user": "alice"}


@app.get("/settings")
def get_settings(_: Annotated[None, Depends(verify_token)]):
    return {"user": "alice", "theme": "dark"}
