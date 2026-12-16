"""第 6 关参考答案。check.py 全部通过之后再打开，和你的写法逐行对比。"""
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="practice 06_middleware")


# 计时中间件：进请求记起点，响应出来塞耗时到响应头。
@app.middleware("http")
async def process_time(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    cost_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time"] = f"{cost_ms:.2f}"
    return response


# CORS：只允许这两个来源的网页跨域访问。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/news")
def get_news():
    return [{"id": 1, "title": "新闻一"}, {"id": 2, "title": "新闻二"}]
