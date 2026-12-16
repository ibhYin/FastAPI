# 03 路由拆分：APIRouter 与项目结构

> 对应练习关卡：`practice/03_routers`
> 代码来源：[_solutions/03_routers/app/](https://github.com/ibhYin/FastAPI/tree/main/_solutions/03_routers/app)

## 这一关解决什么问题

接口一多，单文件 `main.py` 就成了几百行的"上帝文件"：用户、商品、订单的路由混在一起，改一处要在文件里跳来跳去。

规范的结构是**按资源拆文件**：每个资源一个 `APIRouter`，`main.py` 只负责组装。这也是面试里"讲讲你的项目结构"的标准答案素材。

## 原理：路由的组装与分发

目标结构（TASK.md 强制要求）：

```
app/
├── __init__.py
├── main.py              只组装：创建 app + include_router
└── routers/
    ├── __init__.py
    ├── users.py         APIRouter(prefix="/users", tags=["users"])
    └── items.py         APIRouter(prefix="/items", tags=["items"])
```

```mermaid
graph LR
    A["GET /items/99"] --> B["app/main.py<br/>FastAPI 实例"]
    B --> C{"include_router<br/>匹配 prefix"}
    C -- "/users*" --> U["routers/users.py"]
    C -- "/items*" --> I["routers/items.py<br/>item_id=99"]
    I --> D["200 未知商品"]
```

两个关键点：

- `include_router` 把 router 里的所有路由**注册到 app 上**，`prefix` 在这一步生效。路由定义仍在各文件里，但请求由同一个 app 分发。
- `tags` 只影响 /docs 的分组展示，不影响路由行为。

## 代码逐段讲解

### 1. main.py：只组装，不写路由

```python
from fastapi import FastAPI
from app.routers import items, users

app = FastAPI(title="practice 03_routers")

app.include_router(users.router)
app.include_router(items.router)
```

七行，没有任何 `@app.get`。判断一个 main.py 是否合格：**里面能不能只看到组装逻辑**。

### 2. users.py：prefix + tags

```python
from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["users"])

USERS = ["alice", "bob"]

@router.get("")
def list_users():
    return USERS

@router.get("/{name}")
def get_user(name: str):
    return {"name": name}
```

- 路由挂在 **`router`** 上（`@router.get`，不是 `@app.get`），装饰器里的路径**不含 `/users`**——前缀统一由 `prefix` 提供，改前缀只动一处。
- `@router.get("")` 空路径 + prefix `/users` = `GET /users`。
- `tags=["users"]` 让这个文件的路由在 /docs 里归成一组。

### 3. items.py：带默认值的路径参数

```python
router = APIRouter(prefix="/items", tags=["items"])

@router.get("/{item_id}")
def get_item(item_id: int):
    return {"id": item_id, "name": ITEMS.get(item_id, "未知商品")}
```

`ITEMS.get(item_id, "未知商品")`——字典 `.get` 带默认值，查不到不算错误，返回"未知商品"而不是 404（什么时候该 404 是第 04 关的主题）。

## 运行效果

启动：

```bash
cd _solutions/03_routers
uvicorn app.main:app --port 3003
```

/docs 里路由按 `tags` 分成了 **users** 和 **items** 两组——这就是 tags 参数的全部作用：

![/docs 按 tags 分组：users 和 items 两组接口](images/03_swagger_groups.png)

查一个不存在的商品，`ITEMS.get` 的默认值生效，返回 200 + "未知商品"：

![查询 99 号商品：返回 200 与未知商品](images/03_try_99.png)

对应的 curl：

```bash
$ curl -s http://127.0.0.1:3003/items/99
{"id":99,"name":"未知商品"}
```

## 面试问答

**1. 为什么要拆分 APIRouter？`prefix` 和 `tags` 分别干什么？**

拆分让代码按资源组织、避免上帝文件，多人协作不冲突。`prefix` 给整组路由统一加路径前缀（消除重复）；`tags` 决定 /docs 文档里的分组。

**2. `include_router` 到底做了什么？同一个 router 能不能以不同 prefix include 两次？**

它遍历 router 里的路由定义，把"路径 + 方法 + 处理函数"注册到 app 的路由表，prefix 在注册时拼接。可以 include 两次：同一个 router 以 `/v1` 和 `/v2` 各挂一次，两套路径共用同一批处理函数。

**3. `GET /users/me` 和 `GET /users/{name}`，谁必须写在前面？写反了会怎样？**

固定路径 `/users/me` 必须在前。路由按注册顺序匹配，`{name}` 在前会把 "me" 当成用户名吃掉，`/users/me` 永远匹配到 `get_user(name="me")`。

**4. 如果让你讲一下"你项目里目录是怎么组织的"，你会怎么讲？**

参考框架：`main.py` 只做组装（创建 app、include_router、挂异常处理）；`routers/` 按资源分文件，每个文件一个 APIRouter；数据模型放 `models/`（Pydantic schema 与 ORM 模型分开）；业务逻辑不写在路由函数里，下沉到 `services/` 或 CRUD 层。第 03 关的结构就是它的最小版。

## 练习与下一步

- 闭卷完成 `practice/03_routers/TASK.md`，`python check.py` 全 ✓（脚本会检查"main.py 里不许出现路由"）
- 下一关：**04 异常处理**——查不到该返回什么？"未知商品"什么时候该变成 404
