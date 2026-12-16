# 04 异常处理：HTTPException 与自定义异常

> 对应练习关卡：`practice/04_errors`
> 代码来源：[_solutions/04_errors_app.py](https://github.com/ibhYin/FastAPI/blob/main/_solutions/04_errors_app.py)

## 这一关解决什么问题

上一关结尾留的问题：查不到的时候，"未知商品"（200）合适吗？多数场景下应该返回 **404**——"没有这个资源"是一种错误语义，客户端需要靠状态码区分成功和失败。

但错误的种类不止一种：资源不存在（404）、业务规则不允许（400/409）……怎么写才不啰嗦、不重复？FastAPI 的答案分两层：

- **`HTTPException`**：路由里直接 `raise`，框架转成对应状态码的 JSON 响应；
- **自定义异常 + `@app.exception_handler`**：一类业务错误统一一个出口，路由里只管"喊一声出事了"。

注意区分：参数校验失败（422）是 FastAPI 自动处理的，**轮不到你写**——你自己处理的都是"数据合法但业务不允许"的情况。

## 原理：一个异常的四条出路

```mermaid
graph TD
    A["请求进入路由函数"] --> B{"发生了什么？"}
    B -- 参数/请求体不合法 --> C["FastAPI 自动 422<br/>（轮不到你写）"]
    B -- raise HTTPException --> D["内置 handler<br/>status_code + detail"]
    B -- raise BusinessError --> E["@app.exception_handler<br/>统一转 400 + type"]
    B -- 没处理到的异常 --> G["500 Internal Server Error"]
```

两个关键点：

- `raise HTTPException(status_code=404)` 之后，路由函数立刻中断，**不会返回 200**。
- 自定义异常继承自 `Exception`，FastAPI 本来不认识它；注册了 `@app.exception_handler(BusinessError)` 之后，所有 `BusinessError` 都归这个 handler 管。

## 代码逐段讲解

### 1. HTTPException：最直接的错误

```python
@app.get("/orders/{order_id}")
def get_order(order_id: int):
    if order_id not in ORDERS:
        raise HTTPException(status_code=404, detail="订单不存在")
    return {"order_id": order_id, "status": ORDERS[order_id]}
```

查不到就 `raise`，一行表达"中断 + 状态码 + 错误信息"。客户端收到 `404` + `{"detail": "订单不存在"}`。

同一套写法覆盖不同状态码：

```python
# 400：余额不足（业务规则）
if data.amount > BALANCE:
    raise HTTPException(status_code=400, detail="余额不足")

# 409：用户名冲突（和当前资源状态冲突）
if user.username == "admin":
    raise HTTPException(status_code=409, detail="用户名已存在")
```

### 2. 自定义异常：给一类错误一个统一出口

```python
class BusinessError(Exception):
    def __init__(self, message: str):
        self.message = message

@app.exception_handler(BusinessError)
def handle_business_error(request: Request, exc: BusinessError):
    return JSONResponse(status_code=400, content={"detail": exc.message, "type": "business_error"})
```

- `BusinessError` 只描述"出了什么事"，**不知道也不关心**自己会变成什么 HTTP 响应。
- handler 决定状态码和响应格式（这里统一 400 + `type: business_error`）。格式要改只改这一处。

### 3. 路由里：只 raise，不拼格式

```python
@app.get("/coupons/{code}")
def get_coupon(code: str):
    if code not in COUPONS:
        raise BusinessError("优惠券不存在")
    return {"code": code, "discount": COUPONS[code]}
```

路由里没有状态码、没有响应格式——这些知识都集中在 handler 里。

**为什么绕一圈而不直接 `raise HTTPException`？** 优惠券错误可能有十几处。直接抛 HTTPException 意味着每处都要写 `400` 和 `{"detail": ..., "type": ...}`；以后想把格式加个字段（比如 `timestamp`），要改十几处。自定义异常把"业务上出了什么事"和"怎么变成 HTTP 响应"解耦。

## 运行效果

启动：

```bash
cd _solutions
uvicorn 04_errors_app:app --port 3004
```

查 999 号订单（只有 1–3），HTTPException 生效，返回 404：

![查询不存在的订单：404 与 detail](images/04_404.png)

```bash
$ curl -s http://127.0.0.1:3004/orders/999
{"detail":"订单不存在"}
```

查不存在的优惠券，自定义异常走 handler，返回 400，响应里多了 `"type": "business_error"`：

![查询不存在的优惠券：400 与 business_error 类型](images/04_business_error.png)

```bash
$ curl -s http://127.0.0.1:3004/coupons/XXX
{"detail":"优惠券不存在","type":"business_error"}
```

对比两种错误：HTTPException 的响应只有 `detail`；BusinessError 的响应由你的 handler 定制，可以携带任何额外字段。

## 面试问答

**1. `raise HTTPException` 之后，接口返回什么？`detail` 是什么？**

路由函数立刻中断，返回 `status_code` 指定的状态码 + JSON `{"detail": <你传的内容>}`。`detail` 通常放一句人话错误信息，也可以是结构化对象。

**2. 400、401、404、409、422 分别用在什么场景？**

400 请求参数有业务问题（余额不足）；401 未认证（没登录/令牌无效，第 05 关会用）；404 资源不存在；409 和资源当前状态冲突（用户名已存在）；422 请求格式/校验不合法（FastAPI 自动返回）。记忆线索：400 是"你说的不对"，422 是"你说的格式没法处理"，404 是"说的东西没有"，409 是"和现状矛盾"。

**3. 为什么用自定义异常 + exception_handler，而不是直接 raise HTTPException？**

解耦。路由只声明"发生了什么业务事件"，状态码和响应格式集中在 handler 一处定义；N 处使用、1 处维护。另外 handler 统一了响应结构，前端可以靠 `type: business_error` 做统一处理。

**4. Pydantic 校验失败的 422 是谁返回的？想统一改它的响应格式，该怎么做？**

FastAPI（的 `RequestValidationError` 内置 handler）返回的，不用你写。想改格式：注册 `@app.exception_handler(RequestValidationError)`，在 handler 里返回自定义的 JSONResponse。

**5. 代码里出了一个没处理到的异常，FastAPI 默认返回什么？怎么加统一兜底？**

500 Internal Server Error（uvicorn 返回，默认无 JSON body）。兜底：`@app.exception_handler(Exception)` 注册一个 handler，返回 `{"detail": "服务器内部错误"}`——但记住真实项目里还应该在这里记日志、报警。

## 练习与下一步

- 闭卷完成 `practice/04_errors/TASK.md` 的 4 道题，`python check.py` 全 ✓（脚本会检查第 4 题路由里不许直接 raise HTTPException）
- 下一关：**05 依赖注入**——`Depends`：把分页、登录校验这类重复逻辑抽成一个函数
