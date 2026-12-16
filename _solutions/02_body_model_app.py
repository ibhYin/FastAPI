"""第 2 关参考答案。check.py 全部通过之后再打开，和你的写法逐行对比。"""
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="practice 02_body_model")


# 入参模型：接收前端提交的数据，包含成本价。
class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price: float = Field(gt=0)
    cost: float = Field(ge=0)
    tags: list[str] = []


# 出参模型：决定返回给前端哪些字段。没有 cost，所以 cost 永远不会被返回。
class ProductOut(BaseModel):
    id: int
    name: str
    price: float
    tags: list[str]


products: list[dict] = []


@app.post("/products", status_code=201, response_model=ProductOut)
def create_product(product: ProductIn):
    data = product.model_dump()
    data["id"] = len(products) + 1
    products.append(data)
    return data


@app.get("/products", response_model=list[ProductOut])
def list_products():
    return products
