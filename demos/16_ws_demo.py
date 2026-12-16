"""第 16 篇：WebSocket——服务器和浏览器的双向长连接。

运行：cd demos && uvicorn 16_ws_demo:app --port 3016
然后浏览器打开 http://127.0.0.1:3016/ws-page 发消息试。
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI(title="WebSocket")

# 连接管理器：广播时要知道"谁在线"
connected: list[WebSocket] = []


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    """和 HTTP 路由的区别：@app.websocket + WebSocket 对象，send/receive 双向。"""
    await ws.accept()               # 握手完成
    connected.append(ws)
    try:
        while True:
            msg = await ws.receive_text()
            for client in connected:            # 广播给所有在线的人
                await client.send_text(f"收到: {msg}")
    except WebSocketDisconnect:
        connected.remove(ws)        # 对方关页面/断网，这里感知断开


@app.get("/ws-page")
def ws_page():
    return HTMLResponse(HTML_PAGE)   # HTMLResponse 才会让浏览器渲染成页面


HTML_PAGE = """<!doctype html>
<html><meta charset="utf-8"><title>WebSocket 测试</title>
<body style="background:#fafafa;color:#111;font-family:system-ui;padding:24px">
<h3>WebSocket 广播测试</h3>
<input id="msg" placeholder="输入消息回车发送" style="width:300px;padding:6px">
<ul id="log" style="line-height:1.8"></ul>
<script>
const ws = new WebSocket(`ws://${location.host}/ws`);
ws.onmessage = (e) => {
    const li = document.createElement("li");
    li.textContent = e.data;
    document.getElementById("log").appendChild(li);
};
document.getElementById("msg").addEventListener("keydown", (e) => {
    if (e.key === "Enter") { ws.send(e.target.value); e.target.value = ""; }
});
</script>
"""
