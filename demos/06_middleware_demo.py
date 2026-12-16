"""第六课：中间件——每个请求进出的"安检口"。

中间件（middleware）是挂在 app 上的函数：每个请求进来先过它，路由函数执行完，
响应再倒着过一遍。适合放"所有请求都要做的事"：计时、日志、CORS。

运行：cd demos && uvicorn 06_middleware_demo:app --port 3006
"""
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="FastAPI 中间件与 CORS")


# 1. http 中间件：计时。call_next(request) 就是"放行去执行后面的部分"。
@app.middleware("http")
async def add_process_time_header(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)  # 请求继续往里走（后面的中间件→路由）
    cost_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{cost_ms:.1f}"
    return response


# 2. CORS：声明"哪些来源的网页"可以跨域访问这个 API。
#    CORS 的执行者是浏览器：服务器在这里声明规则，浏览器检查后放行或拦截。
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",   # 前端开发服务器（Live Server 等）
        "http://localhost:5500",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/books")
def get_books():
    return [{"id": 1, "title": "三体"}, {"id": 2, "title": "流浪地球"}]
