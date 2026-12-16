"""异步版图书接口：和 books_app.py（同步版）逐条对照，共改 5 处。

1. 引擎：create_engine → create_async_engine，驱动 pymysql → aiomysql
2. 会话：sessionmaker → async_sessionmaker，Session → AsyncSession
3. 查询写法：AsyncSession 没有 .query()，改用 SQLAlchemy 2.0 的 select() 写法
4. 路由：def → async def，所有真正连数据库的调用加 await
5. 依赖：get_db 变成 async 生成器，关会话交给 async with

运行：uvicorn books_app_async:app --port 8020
"""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from models import Book

DATABASE_URL = "mysql+aiomysql://root:fastapi-mysql123@127.0.0.1:3307/fastapi_test?charset=utf8mb4"
engine = create_async_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
    pool_pre_ping=True,
)

# async_sessionmaker：异步版会话工厂
SessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)

app = FastAPI(title="07_orm 图书查询（异步版）")


async def get_db():
    # async with：进来时造会话，出去时自动关，不用手写 try/finally
    async with SessionLocal() as db:
        yield db


class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    category: str | None
    price: float
    stock: int


class BookCreate(BaseModel):
    title: str
    author: str
    category: str | None = None
    price: float = 0.0
    stock: int = 0


@app.get("/books", response_model=list[BookOut])
async def list_books(
    keyword: str | None = None,
    category: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 10,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    # 把筛选条件收进列表，COUNT 和取数据两条 SQL 共用同一组条件
    conditions = []
    if keyword:
        conditions.append(or_(Book.title.like(f"%{keyword}%"),
                              Book.author.like(f"%{keyword}%")))
    if category:
        conditions.append(Book.category == category)

    # select(类) ↔ SELECT ... FROM books；此时只是备好 SQL，还没发
    # db.scalar：执行并直接取"第一行第一列"，拿 COUNT 正好
    total = await db.scalar(
        select(func.count()).select_from(Book).where(*conditions)
    )

    # scalars().all()：执行，从每行结果里取 Book 对象，凑成列表
    result = await db.execute(
        select(Book).where(*conditions).order_by(Book.id)
        .offset((page - 1) * size).limit(size)
    )
    return result.scalars().all()


@app.post("/books", response_model=BookOut, status_code=201)
async def create_book(data: BookCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    book = Book(**data.model_dump())
    db.add(book)            # add 是同步的：只往会话登记，不发 SQL
    await db.commit()       # 这一刻才真正 INSERT
    await db.refresh(book)  # 把数据库生成的 id、created_at 读回来
    return book


@app.get("/books/{book_id}", response_model=BookOut)
async def get_book(book_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    book = await db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="图书不存在")
    return book


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8020)
