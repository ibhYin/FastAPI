from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI(title="FastAPI 类型提示与验证")


@app.get("/users")
def get_users(age: Annotated[int, Query(ge=0, description="年龄，必须大于或等于 0")]):
    # 没有默认值，因此 age 是必填查询参数，例如 /users?age=18。
    # FastAPI 会先把 age 转成整数，再检查它是否大于或等于 0。
    # 缺少参数或验证失败时，FastAPI 会直接返回 HTTP 422。
    return {"age": age}


@app.get("/news/categories/id/{category_id}")
def get_category_by_id(category_id: Annotated[int, Path(ge=1, le=100)]):
    return {"category_id": category_id}


@app.get("/news/categories/name/{category_name}")
def get_category_by_name(category_name: Annotated[str, Path(min_length=2, max_length=10)]):
    return {"category_name": category_name}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", port=3001, reload=True)
