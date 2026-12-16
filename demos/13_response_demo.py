"""第 13 篇：响应进阶——自定义状态码/响应头/Cookie、重定向、流式与文件响应。

运行：cd demos && uvicorn 13_response_demo:app --port 3013
"""
import time

from fastapi import FastAPI
from fastapi.responses import (JSONResponse, PlainTextResponse,
                               RedirectResponse, StreamingResponse)

app = FastAPI(title="响应进阶")


@app.get("/custom")
def custom():
    """要同时控制状态码、响应头和响应体时，直接返回 JSONResponse。"""
    return JSONResponse(
        status_code=201,
        content={"message": "创建成功", "version": "v1"},
        headers={"X-Request-Id": "req-42"},
    )


@app.get("/old-page")
def old_page():
    """重定向：浏览器访问 /old-page 会被引到 /new-page。"""
    return RedirectResponse(url="/new-page", status_code=307)


@app.get("/new-page")
def new_page():
    return {"page": "new"}


@app.get("/report")
def report():
    """流式响应：生成器逐块产出内容，客户端边收边处理，服务端不攒大字符串。"""
    def lines():
        for i in range(1, 4):
            yield f"第 {i} 行，生成于 {time.strftime('%H:%M:%S')}\n"
            time.sleep(0.3)

    return StreamingResponse(lines(), media_type="text/plain")


@app.get("/note", response_class=PlainTextResponse)
def note():
    """response_class 可以整段改默认响应类型（默认 JSON）。"""
    return "这是一段纯文本"
