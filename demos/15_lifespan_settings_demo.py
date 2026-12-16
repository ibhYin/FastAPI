"""第 15 篇：lifespan 生命周期 + Pydantic Settings 配置管理。

依赖：pip install pydantic-settings
运行：APP_ENV=dev uvicorn 15_lifespan_settings_demo:app --port 3015
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic_settings import BaseSettings


# Settings：配置集中管理，从环境变量/.env 读取，带类型校验
class Settings(BaseSettings):
    app_env: str = "dev"          # 环境变量 APP_ENV 覆盖默认值
    db_url: str = "sqlite:///./local.db"
    debug: bool = False

    model_config = {"env_file": ".env"}   # 也支持 .env 文件


settings = Settings()


# lifespan：应用启动前和关闭后各执行一段代码。
# 代替旧写法 @app.on_event("startup") / "shutdown"（已废弃）
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- 启动前：建连接池、预热缓存、加载模型…… ----
    print(f"[启动] env={settings.app_env}, db={settings.db_url}")
    fake_db_pool = {"connections": 5}
    app.state.db_pool = fake_db_pool     # 挂到 app.state，路由里用 request.app.state 取
    yield                                # yield 之前是启动逻辑，之后是关闭逻辑
    # ---- 关闭后：释放连接池、flush 日志…… ----
    print("[关闭] 释放连接池")


app = FastAPI(title="lifespan + Settings", lifespan=lifespan)


@app.get("/config")
def show_config():
    return {"app_env": settings.app_env, "debug": settings.debug}


@app.get("/pool")
def pool_info():
    return {"pool": getattr(app.state, "db_pool", "N/A")}
