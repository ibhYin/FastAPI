"""第 12 篇：表单、Header、Cookie——除了查询参数和 JSON body 之外的来源。

依赖：pip install python-multipart（Form 需要）
运行：cd demos && uvicorn 12_form_demo:app --port 3012
"""
from fastapi import Cookie, FastAPI, Form, Header, Response

app = FastAPI(title="表单、Header 与 Cookie 参数")


@app.post("/signup")
def signup(username: str = Form(...), password: str = Form(...)):
    """表单提交（application/x-www-form-urlencoded）：网页 <form> 的默认格式。"""
    return {"username": username, "password_len": len(password)}


@app.get("/agent")
def agent_info(user_agent: str | None = Header(default=None)):
    """Header 参数：参数名自动对应 User-Agent 请求头（下划线 ↔ 连字符）。"""
    return {"user_agent": user_agent}


@app.get("/visit")
def visit(session_id: str | None = Cookie(default=None)):
    """Cookie 参数：浏览器自动带上的 cookie，服务端用 Cookie() 接。"""
    return {"session_id": session_id, "tip": "先用 Set-Cookie 响应头种下 cookie 才看得到值"}


@app.get("/set-cookie")
def set_cookie():
    """种 cookie 的正确姿势：操作 Response 对象（第 13 篇展开）。"""
    response = Response(content='{"ok": true}', media_type="application/json")
    response.set_cookie(key="session_id", value="abc123", httponly=True, max_age=3600)
    return response
