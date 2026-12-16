# 12 表单、Header 与 Cookie 参数

> 代码来源：[demos/12_form_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/12_form_demo.py)
> 前置依赖：`pip install python-multipart`（`Form` 需要）

## 解决什么问题

参数的来源一共五种：查询参数、路径参数、JSON body、**表单 body**、**Header/Cookie**。前三种在 01、02 关讲过；本篇补齐剩下三种，凑齐"参数从哪来"的完整地图。

| 来源 | 写法 | 典型场景 |
|---|---|---|
| `Form(...)` | `username: str = Form(...)` | 网页 `<form>` 提交、OAuth2 登录（第 08 关） |
| `Header(...)` | `user_agent: str = Header()` | 读 User-Agent、自定义令牌头（X-Token） |
| `Cookie(...)` | `session_id: str = Cookie()` | 会话 cookie、埋点标识 |

## 代码逐段讲解

```python
@app.post("/signup")
def signup(username: str = Form(...), password: str = Form(...)):
    return {"username": username, "password_len": len(password)}
```

`Form(...)` 接收 `application/x-www-form-urlencoded` 格式——**网页 `<form>` 的默认提交格式**，`<input name>` 对应参数名。第 08 关的 `OAuth2PasswordRequestForm` 内部就是一堆 Form 字段。

```python
@app.get("/agent")
def agent_info(user_agent: str | None = Header(default=None)):
    return {"user_agent": user_agent}
```

Header 参数的命名规则：Python 里写 `user_agent`，自动匹配请求头 **`User-Agent`**——下划线对应连字符（`Content-Type` ↔ `content_type`）。自定义头同理：`X-Token` ↔ 参数 `x_token`。

```python
@app.get("/visit")
def visit(session_id: str | None = Cookie(default=None)):
    return {"session_id": session_id}

@app.get("/set-cookie")
def set_cookie():
    response = Response(content='{"ok": true}', media_type="application/json")
    response.set_cookie(key="session_id", value="abc123", httponly=True, max_age=3600)
    return response
```

- `Cookie(default=None)` 读取浏览器自动带上的 cookie；种 cookie 用 `response.set_cookie()`。
- `httponly=True`：JS 读不到这个 cookie（防 XSS 偷 cookie），面试常问。

## 运行效果

```bash
cd demos && uvicorn 12_form_demo:app --port 3012

$ curl -s -X POST http://127.0.0.1:3012/signup -d "username=alice&password=secret123"
{"username":"alice","password_len":9}

$ curl -s http://127.0.0.1:3012/agent -H "User-Agent: my-curl/1.0"
{"user_agent":"my-curl/1.0"}

$ curl -s http://127.0.0.1:3012/set-cookie -i | grep set-cookie
set-cookie: session_id=abc123; Max-Age=3600; httponly; Path=/
```

## 面试问答

**1. Form 和 JSON body 怎么选？**

网页原生 `<form>`、OAuth2 登录这类协议约定用表单；前后端分离的项目默认 JSON。同一个接口只能是一种类型：声明了 Form 字段就不能再收 JSON body（文件上传是 multipart 特例）。

**2. 自定义请求头参数怎么写？**

`x_token: str = Header()` 对应请求头 `X-Token`。要保留连字符原样匹配用 `convert_underscores=False`。

**3. httponly、secure、samesite 分别防什么？**

httponly 防 JS 读 cookie（XSS 偷令牌）；secure 只在 HTTPS 下发送；samesite 限制跨站携带（防 CSRF）。三个都是种 cookie 时的标配。
