# 15 生命周期 lifespan 与配置管理

> 代码来源：[demos/15_lifespan_settings_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/15_lifespan_settings_demo.py)
> 前置依赖：`pip install pydantic-settings`

## 解决什么问题

两个"工程化"刚需：

1. **启动/收尾**：连接池、缓存、加载模型这类资源，要在服务起来之前就绪、关停之后释放——`lifespan`。
2. **配置**：SECRET_KEY、数据库地址不能写死在代码里，要按环境（dev/test/prod）切换——`pydantic-settings`。

## lifespan：启动前与关闭后

```mermaid
graph LR
    A["uvicorn 启动"] --> B["lifespan 进入<br/>建连接池/预热"]
    B --> C["yield：服务运行中<br/>处理所有请求"]
    C --> D["收到关闭信号"]
    D --> E["lifespan 退出<br/>释放资源"]
```

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- 启动前 ----
    print("[启动] 建连接池")
    app.state.db_pool = {"connections": 5}    # 挂到 app.state，路由里能取
    yield                                     # ← 服务在这里运行
    # ---- 关闭后 ----
    print("[关闭] 释放连接池")

app = FastAPI(lifespan=lifespan)
```

- `yield` 之前是启动逻辑，之后是关闭逻辑——和 `get_db` 依赖的写法同构。
- 启动期建立的资源放 `app.state` 上，路由里通过 `request.app.state.db_pool` 访问。
- 旧写法 `@app.on_event("startup")` 已废弃，新代码一律 lifespan。

## Pydantic Settings：配置即校验

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_env: str = "dev"            # 环境变量 APP_ENV 覆盖默认值
    db_url: str = "sqlite:///./local.db"
    debug: bool = False

    model_config = {"env_file": ".env"}   # 同时支持 .env 文件

settings = Settings()    # 模块导入时读一次，全进程共享
```

- 环境变量名**大小写不敏感**地匹配字段名：`APP_ENV=prod` → `app_env="prod"`。
- 类型自动转换 + 校验：`debug` 收到 `"true"/"1"` 自动变 `True`；必填字段缺失会**启动即报错**——配置错误在启动时暴露，而不是运行到一半才炸。
- 不同环境切换：`.env` 文件 + 环境变量，代码零改动。

## 运行效果

```bash
cd demos
APP_ENV=prod uvicorn 15_lifespan_settings_demo:app --port 3015
# 终端立刻看到：[启动] env=prod, db=sqlite:///./local.db

$ curl -s http://127.0.0.1:3015/config
{"app_env":"prod","debug":false}

# Ctrl+C 关停时：[关闭] 释放连接池
```

## 面试问答

**1. lifespan 和中间件的区别？**

lifespan 只在启动/关停各跑一次，管的是**进程级资源**（连接池、后台线程）；中间件管的是**每个请求**。资源和请求的生命周期不同，挂的地方就不同。

**2. 为什么配置要用 Settings 类而不是散落的 os.getenv？**

类型校验 + 默认值集中 + 缺配置启动即报错；IDE 补全、测试时可注入假配置。散落的 getenv 错一个名字要到运行时才炸。

**3. 多环境（dev/test/prod）怎么管理？**

环境变量覆盖 > `.env` 文件 > 类默认值。敏感配置（数据库密码、SECRET_KEY）只在部署环境的变量里，仓库里只有占位（`.env.example`）。
