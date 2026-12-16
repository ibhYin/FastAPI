"""第 9 关的给定应用：你要为它写测试。这个文件不要改。"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="practice 09_testing")

ITEMS = {
    1: {"id": 1, "name": "苹果", "price": 5.5},
    2: {"id": 2, "name": "香蕉", "price": 3.0},
}
_next_id = 3


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price: float = Field(gt=0)


@app.get("/items")
def list_items():
    return list(ITEMS.values())


@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id not in ITEMS:
        raise HTTPException(status_code=404, detail="商品不存在")
    return ITEMS[item_id]


@app.post("/items", status_code=201)
def create_item(item: ItemIn):
    global _next_id
    data = {"id": _next_id, **item.model_dump()}
    ITEMS[_next_id] = data
    _next_id += 1
    return data


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    if item_id not in ITEMS:
        raise HTTPException(status_code=404, detail="商品不存在")
    del ITEMS[item_id]
