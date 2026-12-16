# 13 响应进阶：自定义响应头、重定向与流式

> 代码来源：[demos/13_response_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/13_response_demo.py)

## 解决什么问题

前面所有接口都是"return 一个对象，FastAPI 转成 JSON"。当你需要**同时控制状态码、响应头、响应体类型**，或者做重定向、大文件/长内容输出时，就要直接操作 Response 家族。

## 响应类型地图

| 类 | 用途 |
|---|---|
| `JSONResponse` | JSON（默认）。要同时控制状态码/响应头时直接返回它 |
| `PlainTextResponse` | 纯文本 |
| `RedirectResponse` | 重定向（307/302） |
| `StreamingResponse` | 流式：生成器逐块输出，不攒大内容 |
| `FileResponse` | 文件下载（第 11 篇用过） |

## 代码逐段讲解

### 1. 同时控制三件事：直接返回 JSONResponse

```python
@app.get("/custom")
def custom():
    return JSONResponse(
        status_code=201,
        content={"message": "创建成功", "version": "v1"},
        headers={"X-Request-Id": "req-42"},
    )
```

路由函数正常 return 时，FastAPI 用默认 JSONResponse 帮你打包；自己返回 Response 子类就接管了全部细节。注意：自己返回 JSONResponse 时，`response_model` 的过滤**不再生效**——数据要自己保证干净。

### 2. 重定向

```python
@app.get("/old-page")
def old_page():
    return RedirectResponse(url="/new-page", status_code=307)
```

307 保留原请求方法（POST 还是 POST）；老代码常见 302。RedirectResponse 不写 status_code 默认就是 307。

### 3. 流式响应：生成器进，内容出

```python
@app.get("/report")
def report():
    def lines():
        for i in range(1, 4):
            yield f"第 {i} 行\n"
            time.sleep(0.3)
    return StreamingResponse(lines(), media_type="text/plain")
```

`yield` 一行客户端立刻收到一行，服务端不必把全部内容攒成一个巨大字符串。适合：导出大 CSV、LLM 逐字输出（ChatGPT 打字机效果就是它）、代理大文件。

### 4. 改默认响应类型

```python
@app.get("/note", response_class=PlainTextResponse)
def note():
    return "这是一段纯文本"
```

`response_class` 整段替换该路由的默认响应类型，return 值仍由它包装。

## 运行效果

```bash
cd demos && uvicorn 13_response_demo:app --port 3013

$ curl -s -i http://127.0.0.1:3013/custom | head -6
HTTP/1.1 201 Created
x-request-id: req-42
{"message":"创建成功","version":"v1"}

$ curl -s -i http://127.0.0.1:3013/old-page | head -3
HTTP/1.1 307 Temporary Redirect
location: /new-page

$ curl -s http://127.0.0.1:3013/report
第 1 行，生成于 15:52:01
第 2 行，生成于 15:52:01      ← 逐行到达，不是最后一起到
第 3 行，生成于 15:52:02
```

## 面试问答

**1. 正常 return 和返回 JSONResponse 的区别？**

正常 return 会走 `response_model` 过滤、状态码用路由声明值；直接返回 Response 子类则完全接管（状态码、头、体自己定），`response_model` 失效。需要精细控制时用后者，但数据清洗责任回到自己。

**2. 流式响应适合什么场景？要注意什么？**

大文件/大数据导出、实时日志、LLM 打字机。注意点：生成器抛异常时连接已发送部分头，无法改状态码；Nginx 反代要关 `proxy_buffering` 才能逐块到达。

**3. set-cookie 怎么配合响应？**

任一 Response 对象上调用 `set_cookie(name, value, httponly, secure, samesite, max_age)`；JSONResponse 的三个参数式构造和 set_cookie 可以同时用。
