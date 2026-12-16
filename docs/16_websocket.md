# 16 WebSocket：双向长连接

> 代码来源：[demos/16_ws_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/16_ws_demo.py)

## 解决什么问题

HTTP 是"请求一次、响应一次"的单向模型，客户端不问、服务器不能主动说。聊天室、实时行情、协同编辑需要**服务器主动推**——WebSocket 建立一条双向长连接，双方随时互发消息。

## 原理

```mermaid
graph TD
    A["GET /ws（带 Upgrade: websocket 头）"] --> B["101 Switching Protocols<br/>HTTP 升级为 WS 长连接"]
    B --> C["连接管理器登记"]
    C --> D["循环 receive_text()"]
    D --> E{"收到消息？"}
    E -- 收到 --> F["遍历在线连接广播"]
    F --> D
    E -- WebSocketDisconnect --> G["从管理器移除"]
```

握手仍是 HTTP（`Upgrade` 头），升级成功后协议切换，连接保持打开——这就是"长连接"。

## 代码逐段讲解

```python
connected: list[WebSocket] = []       # 在线连接表（生产环境用 Redis pub/sub 多实例共享）

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()                  # 握手完成，连接正式建立
    connected.append(ws)
    try:
        while True:                    # 长连接 = 循环收消息
            msg = await ws.receive_text()
            for client in connected:   # 广播给所有人
                await client.send_text(f"收到: {msg}")
    except WebSocketDisconnect:        # 对方关页面/断网
        connected.remove(ws)
```

和 HTTP 路由的三点不同：`@app.websocket` 装饰器、处理函数是 `async`（长连接必然异步）、参数是 `WebSocket` 对象。`accept()` 是握手应答，不调用连接不建立。

浏览器端测试页（demo 里附带）用原生 API：

```javascript
const ws = new WebSocket(`ws://${location.host}/ws`);   // ws:// 而非 http://
ws.onmessage = (e) => console.log(e.data);              // 服务器推来的消息
ws.send("你好");                                         // 发给服务器
```

## 运行效果

```bash
cd demos && uvicorn 16_ws_demo:app --port 3016
# 浏览器开两个标签都访问 http://127.0.0.1:3016/ws-page
# 任一标签输入消息回车 → 两个标签同时收到广播
```

![WebSocket 广播测试页：发一条消息，两个连接都收到](images/16_ws_page.png)

/docs 里 WebSocket 端点也能调试（点击后进入独立的 WS 试连界面）。

## 面试问答

**1. WebSocket 和轮询、SSE 怎么选？**

轮询：客户端定时请求，实现最简单、延迟和浪费都最高。SSE：服务器单向推（`StreamingResponse`），HTTP 原生、断线自动重连，适合行情/通知。WebSocket：双向、低延迟，适合聊天/协作/游戏。只需要"服务器→客户端"单向时 SSE 更简单。

**2. 多实例部署下 WebSocket 广播有什么问题？**

连接登记在单进程内存里——两台机器的用户互相收不到广播。生产方案：Redis pub/sub 或消息队列做跨实例广播；网关层（如 Nginx）要配置 WS 升级透传和长连接超时。

**3. WebSocket 怎么做认证？**

握手是 HTTP，可以把令牌放在握手请求的 query/header 里在 `accept()` 前校验，拒绝则 `await ws.close(code=1008)`；连接建立后每个消息也要校验来源会话。绝对不要因为"WS 难认证"就不认证。
