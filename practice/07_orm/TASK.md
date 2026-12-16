# 第 7 关：SQLAlchemy CRUD（闭卷）

> **规则**：不看视频、不复制、不用 AI。凭记忆写。
> 卡住超过 2 分钟，把卡点记在最后的"卡点记录"里，跳过继续。
> **限时 60 分钟。** 写完运行 `python check.py`。

## 前置准备

```bash
# 1. 起数据库（本仓库根目录）
docker compose up -d

# 2. 在本练习目录手写 app.py（可以拆 models.py），并自己写一个 init_db.py
#    运行 python init_db.py 建表
```

- 数据库连接串固定用：`mysql+pymysql://root:fastapi-mysql123@127.0.0.1:3307/fastapi_test?charset=utf8mb4`
- 表名必须是 `books`，字段规格见下表（列名必须一致，check 靠接口验证）。
- **数据必须存 MySQL**——重启服务数据还在。用内存 dict/list 存会在结构检查被刷掉。

## 要做的事

`Book` 表字段：

| 列 | 类型 | 说明 |
|---|------|------|
| `id` | int 主键 | 自增 |
| `title` | VARCHAR(100) | 必填，书名 |
| `author` | VARCHAR(50) | 必填，作者 |
| `category` | VARCHAR(50) | 可空，分类 |
| `price` | NUMERIC(10,2) | 必填，> 0 |
| `stock` | int | 默认 0，库存 |

接口（全部要过 check）：

| # | 接口 | 要求 | 响应 |
|---|------|------|------|
| 1 | `GET /books` | 全部图书 | `[{"id", "title", "author", "category", "price", "stock"}]` |
| 2 | `POST /books` | 请求体按上表（`stock` 可选默认 0），校验失败 FastAPI 自动 422 | **201** + 新图书（含 id） |
| 3 | `GET /books/{book_id}` | 查得到返回；查不到 **404** `{"detail": "图书不存在"}` | 单本图书 |
| 4 | `PUT /books/{book_id}` | 部分更新：只改请求里传了的字段；查不到 **404** | 更新后的图书 |
| 5 | `DELETE /books/{book_id}` | 删除返回 **204**（无响应体）；查不到 **404** | — |
| 6 | `GET /books/search?keyword=` | 按书名**或**作者模糊匹配（LIKE %kw%）。**注意它和第 3 题的注册顺序**——想不起来就复习第 03 关的口头题 | 匹配的图书列表 |

- 请求体模型（Pydantic）和 ORM 模型（SQLAlchemy）**分开写**，响应模型不含多余字段。
- 每个请求一个独立 Session（用 `Depends(get_db)` 注入），**不许用全局 Session**。
- **脚本会检查**：源码里有 `create_engine`、`sessionmaker`、`Session`、`Depends(get_db)`；没有内存存储。

## 自测

```bash
cd practice/07_orm
python check.py
```

## 通过之后

1. **变式**（任选一个，自己改，不用跑 check）
   - `GET /books` 加分页：`page`、`size` 两个查询参数（提示：第 05 关的分页依赖可以复用）
   - 给 `GET /books` 加 `category` 过滤参数
   - 把同步版改成异步：`create_async_engine` + `AsyncSession`（驱动换 `asyncmy`）

2. **口头回答**（像面试一样，说出声，每题 1 分钟内）
   1. ORM 是什么？类、对象和表、行怎么对应？
   2. 一个请求为什么要一个独立 Session？全局 Session 有什么问题？
   3. `filter()` 的 LIKE 查询为什么没有 SQL 注入风险？手拼 f-string 会怎样？
   4. 价格为什么用 NUMERIC 不用 FLOAT？
   5. `commit()` 和 `refresh()` 分别做了什么？为什么增删改之后要 refresh？
   6. 表结构上线后要加一列，怎么办？（引出 Alembic）

3. **对答案**：打开 `../../_solutions/07_orm/`（`books_app.py` 是完整 CRUD）。

4. **用 AI**：把你的代码和口头答案发给 AI，让它 review 并模拟追问。**到这一步才用 AI。**

## 卡点记录

（第几题、卡在哪、最后怎么解决的）

