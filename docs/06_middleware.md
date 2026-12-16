# 06 中间件与 CORS：所有请求的必经之路

> 对应练习关卡：`practice/06_middleware`
> 代码来源：[demos/06_middleware_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/06_middleware_demo.py)

## 这一关解决什么问题

有些逻辑**每个请求都要做**：记耗时、写访问日志、放行跨域请求。写在每个路由函数里？改一处要改 N 处。

**中间件（middleware）**是挂在 app 上的"安检口"：请求进来先过它，路由函数执行完，响应再倒着过一遍。FastAPI 还内置了 `CORSMiddleware` 解决前端跨域问题——面试里"CORS 是什么、怎么解决"是后端高频题。

## 原理：请求的洋葱模型

```mermaid
graph LR
    A["请求"] --> M1["中间件 1（计时）<br/>进"]
    M1 --> M2["中间件 2（CORS）<br/>进"]
    M2 --> R["路由函数"]
    R --> M2["中间件 2（CORS）<br/>出"]
    M2 --> M1["中间件 1（计时）<br/>出"]
    M1 --> B["响应"]
```

- 请求**按注册顺序**穿过中间件进入路由，响应**倒序**穿出——像洋葱。
- `call_next(request)` 就是"放行，去执行里面的部分"，拿到的是里面所有层处理完的响应。

## 代码逐段讲解

### 1. 计时中间件：装饰器式

```python
import time

@app.middleware("http")
async def add_process_time_header(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)  # 放行：后面的中间件 → 路由 → 返回
    cost_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{cost_ms:.1f}"
    return response
```

- `call_next` 之前是"进"（处理请求），之后是"出"（处理响应）。
- `time.perf_counter()` 是单调高精度时钟，专门用来计时（`time.time()` 会被系统调时干扰）。

### 2. CORS：挂载官方中间件

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
```

`allow_origins` 写明具体来源。`["*"]` 表示任何网站都能在前端页面上调你的 API——开发图省事可以，上生产就是安全隐患。

### 3. 理解 CORS：谁在拦截？

关键认知（面试常考）：**CORS 的拦截者是浏览器，不是服务器。**

- 浏览器安全策略（同源策略）默认不让 A 网页读 B 域名的响应。
- 服务器通过 CORS 响应头**声明**"哪些来源可以读我的响应"，浏览器看到声明才放行。
- 所以 curl / Postman / 服务器之间互相调用**没有 CORS 概念**——它们不是浏览器，拦不住。

带 `Origin` 头看响应头的变化（对照上面代码）：

```bash
$ curl -s -i -H "Origin: http://127.0.0.1:5500" http://127.0.0.1:3006/books | head -8
access-control-allow-origin: http://127.0.0.1:5500    ← 白名单里的来源：放行

$ curl -s -i -H "Origin: http://evil.com" http://127.0.0.1:3006/books | head -8
（没有 access-control-allow-origin 头）                ← 白名单外：浏览器将拦截响应
```

注意第二种情况 curl 依然拿到 **200 和完整数据**——服务器照常服务，只是缺了放行声明，浏览器才不读。

### 4. 预检请求（preflight）

非简单请求（比如带自定义头、`Content-Type: application/json` 的请求）发出前，浏览器会先发一个 **OPTIONS** 请求问服务器"允不允许"：

```bash
$ curl -s -i -X OPTIONS \
    -H "Origin: http://127.0.0.1:5500" \
    -H "Access-Control-Request-Method: GET" \
    http://127.0.0.1:3006/books
access-control-allow-origin: http://127.0.0.1:5500
access-control-allow-methods: DELETE, GET, HEAD, OPTIONS, PATCH, POST, PUT
access-control-max-age: 600
```

`access-control-max-age: 600` 表示浏览器可以把这个"放行许可"缓存 10 分钟。这些预检响应是 `CORSMiddleware` 自动处理的，你一行代码都不用写。

## 运行效果

启动：

```bash
cd demos
uvicorn 06_middleware_demo:app --port 3006
```

Try it out 任意接口，**Response headers** 里能看到中间件塞进去的耗时头：

![响应头里的 x-process-time-ms：中间件对每个响应生效](images/06_middleware_header.png)

## 面试问答

**1. 中间件是什么？它和路由函数、依赖的执行顺序？**

中间件是 app 级的钩子，所有请求先过中间件再进路由。顺序：中间件（进）→ 依赖（Depends，先于路由函数解析）→ 路由函数 → 依赖的收尾 → 中间件（出）。依赖比中间件"更靠近业务"，中间件更通用。

**2. CORS 解决什么问题？服务器扮演什么角色？**

浏览器的同源策略默认禁止网页读取跨域响应；CORS 是服务器用响应头声明"哪些来源可以读"。服务器只负责声明，拦截动作由浏览器执行——所以 curl 不受 CORS 影响。

**3. 什么是预检请求？什么时候触发？**

浏览器对非简单请求先发的 OPTIONS 探路请求，询问服务器是否允许实际请求。触发条件：自定义头（如 `Authorization`）、非简单方法（PUT/DELETE）、非简单 Content-Type（`application/json`）。简单 GET/POST 不预检。

**4. `allow_origins=["*"]` 的问题？**

任何网站的页面都能带着用户的浏览器环境调你的 API（配合 cookie 会变成 CSRF 风险面）。生产环境写明确来源白名单；确需通配时用 `allow_origin_regex` 限定模式。

**5. 常见中间件有哪些？**

CORS（跨域）、GZip（响应压缩）、Session（会话）、HTTPSRedirect、TrustedHost（Host 校验），以及自研的日志/耗时/限流中间件。判断标准：这件事是不是"所有请求都要做且与业务无关"。

## 练习与下一步

- 闭卷完成 `practice/06_middleware/TASK.md` 的 3 道题，`python check.py` 全 ✓
- 下一关：**07 SQLAlchemy CRUD**——接口后面的数据终于落库了
