# 05 依赖注入：Depends 复用逻辑

> 对应练习关卡：`practice/05_dependencies`
> 代码来源：[_solutions/05_dependencies_app.py](https://github.com/ibhYin/FastAPI/blob/main/_solutions/05_dependencies_app.py)

## 这一关解决什么问题

两个接口都要分页（`page`、`size` 参数 + 校验），两个接口都要校验令牌。不抽公共逻辑的话，每个路由函数都重复一遍参数声明和 if 判断——改一处漏一处。

`Depends` 的答案：把公共逻辑写成**普通函数**，声明为依赖。FastAPI 负责调用它、解析它的参数、把结果交给路由。这就是**依赖注入**：路由不自己造工具，声明"我需要什么"，框架负责递进来。

## 原理：FastAPI 怎么处理一个依赖

```mermaid
graph TD
    A["GET /products?page=2&size=5"] --> B["解析路由签名<br/>发现 Depends(pagination)"]
    B --> C["调用 pagination(page=2, size=5)<br/>它自己的参数也被 FastAPI 解析校验"]
    C --> D["返回 dict"]
    D --> E["注入到路由参数 p"]
    E --> F["路由函数执行"]
```

两个关键点：

- 依赖就是一个**普通函数**，没有装饰器、没有基类。它自己的参数同样被 FastAPI 当成查询参数解析校验——第 01 关的知识在依赖里全部适用。
- 依赖可以**有返回值**（结果注入路由），也可以**没有返回值**（只做校验，不合格就 raise）。

## 代码逐段讲解

### 1. 分页依赖：一个普通函数

```python
def pagination(page: Annotated[int, Query(ge=1)] = 1,
               size: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"page": page, "size": size, "skip": (page - 1) * size}
```

`page`、`size` 是查询参数（带校验），`skip` 是算好的偏移量。函数返回一个 dict 给路由用。

### 2. 两个接口共用同一个依赖

```python
@app.get("/products")
def list_products(p: Annotated[dict, Depends(pagination)]):
    return {"page": p["page"], "size": p["size"],
            "items": PRODUCTS[p["skip"]:p["skip"] + p["size"]]}

@app.get("/orders")
def list_orders(p: Annotated[dict, Depends(pagination)]):
    return {"page": p["page"], "size": p["size"],
            "orders": ORDERS[p["skip"]:p["skip"] + p["size"]]}
```

路由函数不声明 `page`/`size`，只声明 `p: Depends(pagination)`。分页规则改动（比如 `size` 上限调 50）只改 `pagination` 一处，两个接口同时生效——这就是复用。

### 3. 只校验、不返回的依赖

```python
def verify_token(token: str | None = None):
    if token != TOKEN:
        raise HTTPException(status_code=401, detail="无效的令牌")

@app.get("/me")
def get_me(_: Annotated[None, Depends(verify_token)]):
    return {"user": "alice"}
```

- `verify_token` 合格时不返回任何东西，只负责"不合格就 `raise 401`"。放行 = 不抛异常。
- `token` 写成可选（默认 `None`）：缺失时走 `verify_token` 的判断返回 **401**；如果声明成必填，FastAPI 会在它缺失时直接 **422**——语义就错了（"没带令牌"是认证失败，不是请求格式错误）。
- 路由参数用 `_` 接收（不需要返回值）。

## 运行效果

启动：

```bash
cd _solutions
uvicorn 05_dependencies_app:app --port 3005
```

/docs 里 4 个接口；`/me` 和 `/settings` 都有一个可选的 `token` 查询参数——它们共用同一个 `verify_token`：

![/docs：四个接口，/me 与 /settings 共用令牌校验](images/05_swagger.png)

不带令牌访问 `/me`，依赖里 raise 的 401 生效：

![无令牌访问 /me：401 与无效的令牌](images/05_401.png)

```bash
$ curl -s http://127.0.0.1:3005/me
{"detail":"无效的令牌"}
```

带上正确令牌，放行：

![带 token=secret123 访问 /me：200](images/05_200.png)

```bash
$ curl -s "http://127.0.0.1:3005/me?token=secret123"
{"user":"alice"}
```

## 面试问答

**1. 什么是依赖注入？FastAPI 里 `Depends` 解决了什么问题？**

组件不自己创建所需的东西，而是声明依赖、由框架负责构造并传入。`Depends` 解决的是**横切逻辑复用**：分页、认证、数据库会话（第 07 关的 `get_db`）这类逻辑写一次，多个接口声明依赖即可。

**2. 一个普通函数怎么就成了"依赖"？它自己的参数从哪来？**

被 `Depends()` 包装（或声明在签名里）就是依赖，没有任何额外仪式。它自己的参数也由 FastAPI 解析——查询参数、路径参数、甚至其他依赖都可以，所以依赖可以嵌套。

**3. 依赖的返回值怎么在路由里拿到？只做校验、不需要返回值的依赖怎么写？**

路由参数声明 `p: Annotated[dict, Depends(pagination)]`，返回值就注入到 `p`。纯校验依赖：函数合格时无返回值、不合格时 raise，路由参数用 `_` 接收。

**4. 多个接口共用同一个依赖，有哪几种挂法？**

三种：① 参数级——写在路由函数参数里（本关用法）；② router 级——`APIRouter(dependencies=[Depends(verify_token)])`，整组路由生效；③ app 级——`FastAPI(dependencies=[...])`，全局生效。范围越大的越适合"每个请求都必须做"的事（如全局鉴权）。

**5. 同一个请求里，同一个依赖会执行几次？（追问：`use_cache` 是什么？）**

默认只执行一次。FastAPI 按依赖的可调用对象缓存结果，同请求内多次声明 `Depends(pagination)` 只调用一次、共享结果。`use_cache=False` 可以关掉缓存，让每次声明都真正执行（比如两个依赖各自需要独立的随机值/时间戳）。

## 练习与下一步

- 闭卷完成 `practice/05_dependencies/TASK.md` 的 3 道题，`python check.py` 全 ✓（脚本会检查 `Depends(` 的使用）
- 05 关全部通过后，你就具备了写一个完整小项目的全部基础。下一站：SQLAlchemy CRUD（`_solutions/07_orm/` 已有示例，练习关卡学到后再建）
