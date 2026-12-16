"""第四步：图书查询接口——把 ORM 接进 FastAPI。

一次请求的完整旅程（面试常问）：
    请求进来 → 依赖 get_db() 造一个专属 Session
    → 路由函数用 Session 查出 ORM 对象
    → FastAPI 按 response_model 把对象转成 JSON
    → 请求结束，get_db() 的 finally 把 Session 关掉（连接归还连接池）

运行：cd _solutions/07_orm && uvicorn books_app:app --port 8020
然后浏览器打开 http://127.0.0.1:8020/docs 可以点着试
"""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, or_
from sqlalchemy.orm import Session, sessionmaker

from models import Book

DATABASE_URL = "mysql+pymysql://root:fastapi-mysql123@127.0.0.1:3307/fastapi_test?charset=utf8mb4"
# 学习期 echo=True 看SQL；现在接口跑起来了，关掉 echo 让日志清爽，其余池参数同 01_engine.py
engine = create_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
    pool_pre_ping=True,
)

# sessionmaker：Session 的"工厂"。预绑好 engine，之后 SessionLocal() 每次出一个新会话
# expire_on_commit=False：commit 后不把对象属性作废，避免再次访问属性时偷偷补发 SQL
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

app = FastAPI(title="07_orm 图书查询")


# 依赖：每个请求发一个独立 Session，请求结束必须关——
# Session 不能做成全局的（面试常问：全局 Session 会被并发请求共用，
# 事务互相搅和；一个请求一个 Session，天然隔离，用完归还连接）
def get_db():
    db = SessionLocal()
    try:
        yield db          # 把 db 交给路由函数用
    finally:
        db.close()        # 路由函数跑完（无论成功报错）必经这里


class BookOut(BaseModel):
    """响应模型：声明该给前端看哪些字段。模型对象按这里列的字段"过安检"再出门"""
    model_config = ConfigDict(from_attributes=True)  # 允许从 ORM 对象上读字段

    id: int
    title: str
    author: str
    category: str | None
    price: float
    stock: int


class BookCreate(BaseModel):
    """创建数据的类（请求体模型）：POST 上来的 JSON 按它校验。
    和 BookOut 分开写——收数据的类不该带 id（id 由数据库生成），该必填的必填"""
    title: str
    author: str
    category: str | None = None
    price: float = 0.0
    stock: int = 0


@app.get("/books", response_model=list[BookOut])
def list_books(
    keyword: str | None = None,   # 按书名/作者模糊搜
    category: str | None = None,  # 按分类精确过滤
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 10,
    db: Annotated[Session, Depends(get_db)] = None,
):
    query = db.query(Book)  # 此刻只是"备好了 SELECT * FROM books"，还没发 SQL

    if keyword:
        # 模糊匹配：% 是通配符。filter() 走参数绑定，没有 SQL 注入风险（面试常问）：
        # 如果手拼 f"'%{keyword}%'" 到 SQL 字符串里，keyword 填 ' OR 1=1 -- 就出事了
        query = query.filter(or_(Book.title.like(f"%{keyword}%"),
                                 Book.author.like(f"%{keyword}%")))
    if category:
        query = query.filter(Book.category == category)

    total = query.count()  # 同条件下的总数（SELECT COUNT(*)），前端算总页数用

    # 分页 ↔ SQL 的 LIMIT size OFFSET (page-1)*size
    # all() 这一步才真正发 SQL、拿到 Book 对象列表
    books = query.order_by(Book.id).offset((page - 1) * size).limit(size).all()
    return books  # FastAPI 会用 BookOut 逐个转换再返回


@app.post("/books", response_model=BookOut, status_code=201)
def create_book(data: BookCreate, db: Annotated[Session, Depends(get_db)]):
    # data 是 BookCreate（Pydantic 校验过的）；** 展开成 Book 对象（ORM 只认 ORM 类）
    book = Book(**data.model_dump())
    db.add(book)      # 攒进会话
    db.commit()       # commit 这一刻才真正发 INSERT
    db.refresh(book)  # 自增 id、created_at 是数据库生成的，refresh 把它们读回对象
    return book


@app.get("/books/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Annotated[Session, Depends(get_db)]):
    # Session.get(类, 主键)：按主键查（SELECT ... WHERE id=...），
    # 会先看"身份字典"缓存，同一会话里查过的不重复发 SQL
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="图书不存在")
    return book


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8020)
