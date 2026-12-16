from fastapi import APIRouter

# prefix 会加在这个文件里每一个路由的前面；tags 决定它们在 /docs 里归在哪一组。
router = APIRouter(prefix="/users", tags=["users"])

USERS = ["alice", "bob"]


# 空字符串 + prefix "/users" 就是 /users。
@router.get("")
def list_users():
    return USERS


@router.get("/{name}")
def get_user(name: str):
    return {"name": name}
