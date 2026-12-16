"""只负责组装：创建应用，把各个 router 挂进来。这里不写任何路由。"""
from fastapi import FastAPI

from app.routers import items, users

app = FastAPI(title="practice 03_routers")

app.include_router(users.router)
app.include_router(items.router)
