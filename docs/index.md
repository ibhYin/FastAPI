# FastAPI 闭卷练习教程

一套面试导向的 FastAPI 图文教程。每篇对应一个练习关卡：**原理图 + 代码逐段讲解 + 真实运行截图 + 面试问答**。

配套的闭卷练习（TASK.md + check.py 自动评分）在 [GitHub 仓库](https://github.com/ibhYin/FastAPI) 的 `practice/` 目录。

!!! tip "姊妹篇：交互式 RPC 课程"
    正在准备手写 RPC 框架？配套的**交互式课程**在这里：[RPC 手写前的必修课](rpc-course/)——单选/填空/问答即时判分，进度自动保存，离线可用（双击 `index.html` 就能学）。

## 怎么配合使用

推荐的循环是：**看课 → 闭卷写 → 跑 check → 再来读教程**。

- 闭卷练习阶段：别看教程。卡住了先记卡点，check 通过后再回来读，查漏补缺。
- 复习 / 备面试阶段：教程按"原理 → 代码 → 运行效果 → 面试问答"组织，适合快速过一遍。

详细的看课循环见仓库里 [practice/README.md](https://github.com/ibhYin/FastAPI/blob/main/practice/README.md)。

## 目录

### 基础

| 篇 | 知识点 | 对应练习关卡 |
|---|---|---|
| [01 参数校验](01_params.md) | 路径参数 / 查询参数 / Annotated 校验 | `practice/01_params` |
| [02 请求体与响应模型](02_body_model.md) | Pydantic 模型 / response_model | `practice/02_body_model` |
| [03 路由拆分](03_routers.md) | APIRouter / 项目结构 | `practice/03_routers` |
| [04 异常处理](04_errors.md) | HTTPException / 自定义异常 | `practice/04_errors` |
| [05 依赖注入](05_dependencies.md) | Depends / 复用逻辑 | `practice/05_dependencies` |

### 进阶

| 篇 | 知识点 | 对应练习关卡 |
|---|---|---|
| [06 中间件与 CORS](06_middleware.md) | 洋葱模型 / 跨域 / 预检 | `practice/06_middleware` |
| [07 SQLAlchemy CRUD](07_orm.md) | ORM / Session / Alembic | `practice/07_orm` |
| [08 JWT 认证](08_jwt.md) | OAuth2 密码模式 / bcrypt | `practice/08_jwt` |
| [09 pytest 测试](09_testing.md) | TestClient / 两轮考试评分 | `practice/09_testing` |
| [10 完整项目分层架构](10_project.md) | 简历项目组装指南 | 自行搭建 |

### 生产常用

| 篇 | 知识点 |
|---|---|
| [11 文件上传与下载](11_upload.md) | UploadFile / 路径穿越防护 |
| [12 表单、Header 与 Cookie](12_form_header_cookie.md) | Form / Header / Cookie 参数 |
| [13 响应进阶](13_response.md) | Response 家族 / 流式响应 |
| [14 后台任务](14_background_tasks.md) | BackgroundTasks / 与 Celery 的边界 |
| [15 生命周期与配置](15_lifespan_settings.md) | lifespan / Pydantic Settings |
| [16 WebSocket](16_websocket.md) | 双向长连接 / 广播 |
| [17 部署](17_deploy.md) | gunicorn / Docker / Nginx |

## 约定

- 代码示例全部来自仓库的 `demos/` 和 `_solutions/`，可复制可运行。
- 运行截图均来自本地实际运行的服务，环境：Python 3.13 + FastAPI 0.165。
- 本站内容全部原创，欢迎 Star / Fork 自用。
