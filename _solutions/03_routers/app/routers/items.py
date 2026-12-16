from fastapi import APIRouter

router = APIRouter(prefix="/items", tags=["items"])

ITEMS = {1: "苹果", 2: "香蕉"}


@router.get("")
def list_items():
    return [{"id": item_id, "name": name} for item_id, name in ITEMS.items()]


@router.get("/{item_id}")
def get_item(item_id: int):
    return {"id": item_id, "name": ITEMS.get(item_id, "未知商品")}
