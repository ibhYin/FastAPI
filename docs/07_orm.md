# 07 SQLAlchemy CRUD：接口接上数据库

> 对应练习关卡：`practice/07_orm`（需要先 `docker compose up -d` 起 MySQL）
> 代码来源：[_solutions/07_orm/](https://github.com/ibhYin/FastAPI/tree/main/_solutions/07_orm)（`books_app.py` 是完整 CRUD）

## 这一关解决什么问题

第 02 关的数据存在内存 list 里，服务一重启就没了。真实应用的数据要放进数据库。

**ORM（对象关系映射）**让你用 Python 类和对象操作数据库，不手写 SQL：

| Python 世界 | 数据库世界 |
|---|---|
| 类（`class Book`） | 表（`books`） |
| 类的属性（`title`） | 列（`title VARCHAR(100)`） |
| 一个实例（`Book(title="三体")`） | 一行记录 |
| `session.query(Book).all()` | `SELECT * FROM books` |

FastAPI + SQLAlchemy 的标准组合：ORM 模型管表，Pydantic 模型管接口出入参，依赖注入管 Session 生命周期。

## 原理：一个请求的完整旅程

```mermaid
graph TD
    A["POST /books JSON"] --> B["BookCreate 校验<br/>（Pydantic 模型）"]
    B --> C["路由函数"]
    C --> D["Depends(get_db)<br/>开一个新 Session"]
    D --> E["Book(**data) ORM 对象<br/>db.add + commit → INSERT"]
    E --> F["db.refresh → 读回自增 id"]
    F --> G["BookOut 过滤 → JSON"]
    G --> H["get_db 的 finally<br/>Session.close 连接归还连接池"]
```

三个关键角色：

- **engine**：连接池，全进程一个（`create_engine` 在模块顶层执行一次）。
- **Session**：一次数据库会话，**每个请求一个**，用完必须关。
- **模型**：ORM 模型（`models.py` 的 `Book`）和 Pydantic 模型（`BookCreate`/`BookOut`）**各管各的**。

## 代码逐段讲解

### 1. ORM 模型：类映射表

```python
class Base(DeclarativeBase):
    pass  # 所有模型的"祖先"，登记在 Base.metadata 里

class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)          # 自增主键
    title: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    author: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[str | None] = mapped_column(String(50))   # 可空列 ↔ str | None
    price: Mapped[float] = mapped_column(Numeric(10, 2))
    stock: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

三个面试细节都写进了注释：`index=True` 建索引避免全表扫描；**价格用 `Numeric` 不用 `Float`**（浮点算钱丢精度）；`server_default=func.now()` 让数据库生成时间戳，不依赖客户端时钟。

### 2. Session 依赖：每个请求一个，用完必关

```python
engine = create_engine(DATABASE_URL, pool_size=5, max_overflow=10,
                       pool_recycle=3600, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def get_db():
    db = SessionLocal()
    try:
        yield db          # 把 db 交给路由函数用
    finally:
        db.close()        # 无论成功报错，请求结束必经这里
```

**为什么不能全局一个 Session？**（面试常问）Session 不是线程/并发安全的：两个请求共用一个 Session，事务互相搅和。一个请求一个 Session，天然隔离，用完归还连接池。`expire_on_commit=False` 避免 commit 之后访问属性时再偷偷发一次 SELECT。

### 3. 读：查询的"惰性"

```python
query = db.query(Book)                      # 此刻只是备好 SELECT，还没发 SQL
query = query.filter(or_(Book.title.like(f"%{kw}%"),     # 拼条件
                         Book.author.like(f"%{kw}%")))
total = query.count()                        # 发 COUNT(*)
books = query.offset((page-1)*size).limit(size).all()  # 发 SELECT，拿到对象列表
```

`filter()` 走**参数绑定**，LIKE 的 `%` 只拼在参数值上，没有 SQL 注入风险。如果手拼 `f"'%{kw}%'"` 到 SQL 字符串里，`kw` 填 `' OR 1=1 --` 就出事了——这是面试必答题。

### 4. 增、改、删

```python
# 增：Pydantic 模型 → ORM 对象 → add/commit/refresh
book = Book(**data.model_dump())
db.add(book)
db.commit()          # commit 这一刻才真正发 INSERT
db.refresh(book)     # 自增 id、created_at 是数据库生成的，refresh 读回对象

# 改：只改传了的字段（部分更新）
for field, value in data.model_dump(exclude_unset=True).items():
    setattr(book, field, value)
db.commit()          # ORM 对象已修改，commit 才发 UPDATE

# 删：204 不返回内容
db.delete(book)
db.commit()
```

`refresh` 的原因：`id` 和 `created_at` 是数据库生成的，Python 对象上还是空的，refresh 把它们读回来。

### 5. Pydantic 模型和 ORM 模型的翻译

```python
class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # 允许从 ORM 对象读字段
    id: int
    title: str
    ...
```

路由返回 ORM 对象时，`response_model=BookOut` 靠 `from_attributes=True` 把对象的属性读出来转成 JSON。**ORM 模型不继承 Pydantic，Pydantic 模型也不建表**——两套体系，靠 response_model 桥接。

## 运行效果

前置：仓库根目录 `docker compose up -d`，然后 `_solutions/07_orm/` 里 `python init_db.py`（建表 + 灌 8 本测试书）。

```bash
cd _solutions/07_orm
uvicorn books_app:app --port 3007
```

六个端点的完整 CRUD（BookCreate / BookOut / BookUpdate 三个模型也自动出现在文档里）：

![books 完整 CRUD：GET/POST/search/PUT/DELETE 与三个 Pydantic 模型](images/07_swagger.png)

POST 一本真实图书，返回 201 带自增 id——数据已经落进 MySQL，重启服务也还在：

![创建图书：201 与数据库生成的 id](images/07_post_201.png)

```bash
$ curl -s "http://127.0.0.1:3007/books/search?keyword=三体" | head -c 200
[{"id":2,"title":"三体",...},{"id":8,"title":"三体Ⅱ·黑暗森林",...}]
```

## 表结构上线后要改怎么办：Alembic

练习阶段用 `create_all()` 建表足够；但它**只会建新表，不会改已有表**。线上加列、改列类型、加索引，用 **Alembic**（SQLAlchemy 官方迁移工具）：

```bash
pip install alembic
alembic init migrations            # 初始化，生成 alembic.ini + migrations/

# 1. 在 migrations/env.py 里指向你的 Base 和 DATABASE_URL
# 2. 改了 models.py 之后，自动生成迁移脚本（对比模型和库的差异）
alembic revision --autogenerate -m "add books.category"

# 3. 应用到数据库
alembic upgrade head               # 执行所有未应用的迁移
alembic downgrade -1               # 回滚一步（出事时的后悔药）
```

核心概念：**迁移脚本是有序的版本链**，每个脚本记录"这步改什么、上一步是谁"。面试被问"表结构怎么管理"，答"Alembic 版本化迁移 + upgrade/downgrade 可回滚"就是标准答案。

## 面试问答

**1. ORM 是什么？优缺点？**

对象关系映射：用类/对象代替 SQL 操作数据库。优点：开发快、可移植（换数据库改连接串即可）、防注入（参数绑定）。缺点：复杂查询（多表统计、窗口函数）不如手写 SQL 直观，性能敏感场景需要懂它生成的 SQL（`echo=True` 打印出来看）。

**2. 为什么每个请求一个 Session？**

Session 持有一个数据库事务和一级缓存，不是并发安全的。全局共用会互相污染事务；每请求一个天然隔离，`get_db` 的 finally 保证请求结束必关，连接归还连接池复用。

**3. LIKE 查询为什么没有 SQL 注入？**

`filter(Book.title.like(f"%{kw}%"))` 中 kw 是**参数**，SQLAlchemy 发送预编译语句（`LIKE %s` + 参数），数据库不会把参数值当 SQL 代码解析。手拼 f-string 才会把用户输入当代码——注入就是这么来的。

**4. `commit()` 和 `refresh()` 分别做什么？**

commit 把会话里积累的 INSERT/UPDATE/DELETE 打包成一个事务发给数据库并提交；refresh 重新 SELECT 把数据库生成的字段（自增 id、时间戳）读回对象。增删改后要拿到数据库生成的值就必须 refresh。

**5. `get_db` 里为什么用 `yield` 而不是 return？**

`yield` 让 get_db 成为带清理逻辑的生成式依赖：yield 之前是"进"（建 Session），之后是"出"（关 Session）——路由无论正常返回还是抛异常，finally 都会执行。`return` 做不到"用完清理"。

**6. 表结构要改，怎么安全上线？**

Alembic 版本化迁移：`autogenerate` 对比模型与库的差异生成脚本 → 评审脚本 → `upgrade head` 应用，出问题 `downgrade` 回滚。绝不在生产库手敲 DDL。

## 练习与下一步

- 闭卷完成 `practice/07_orm/TASK.md` 的 6 道题，`python check.py` 全 ✓（含"数据必须真进数据库"的直连检查）
- 下一关：**08 JWT 认证**——登录接口、令牌签发与保护路由
