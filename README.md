# FastAPI 交互式课程 + 闭卷练习关卡

面试导向的 FastAPI 学习仓库：交互式课程学知识，闭卷关卡验掌握。站点入口：<https://ibhyin.github.io/FastAPI/>

🎮 **主学习线 · 交互式课程**：[FastAPI 交互式教程](https://ibhyin.github.io/FastAPI/fastapi-course/)（源码在 [`fastapi-course/`](fastapi-course/)）——**17 课 225 题**（单选 71 / 填空 69 / 问答 65 / 代码题 20），小节知识紧跟题目：即时判分、进度保存，双击 `index.html` 离线可学

🎮 **姊妹项目 · 交互式 RPC 课程**：[在线学习](https://ibhyin.github.io/FastAPI/rpc-course/)（源码在 [`rpc-course/`](rpc-course/)）——手写 RPC 框架前的必修课 6 课，单文件零依赖，双击 `index.html` 离线可学

🎮 **姊妹项目 · 爬虫入门到精通**：[在线学习](https://ibhyin.github.io/FastAPI/crawler-course/)（源码在 [`crawler-course/`](crawler-course/)）——16 课全链路爬虫教程 179 题，每个事实都有核对过的出处，单文件零依赖，双击 `index.html` 离线可学

闭卷规则只有一条：**不看任何资料，手写代码，`python check.py` 全部 ✓ 才算掌握。**

学习方法（看课循环、变式、面试口头题）见 [practice/README.md](practice/README.md)。

## 目录结构

```
├── fastapi-course/  # FastAPI 交互式课程（index.html 单文件 + 两个测试脚本）
├── rpc-course/      # RPC 交互式课程（同构，手写 RPC 框架前的必修课）
├── crawler-course/  # 爬虫入门到精通（同构，16 课全链路爬虫教程）
├── landing/         # 站点首页：三个课程的入口
├── practice/        # 练习关卡：NN_xxx/TASK.md + check.py，在这里闭卷写代码
└── _solutions/      # 参考答案：写完并通过 check 之后再看

本地 MySQL(3307) + Redis(6380) 的容器编排在根目录 `docker-compose.yml`，07_orm 关卡用。
```

## 改课程内容

课程数据在各课程 `index.html` 的 `course-data` script 块里（`fastapi-course/`、`rpc-course/`、`crawler-course/`）。改完必跑该课程目录下的两个测试：

```bash
node fastapi-course/test-logic.mjs    # 判分逻辑
node fastapi-course/test-data.mjs     # 出题铁律（每题只考上方讲过的内容、题型齐全等）
node rpc-course/test-logic.mjs
node rpc-course/test-data.mjs
node crawler-course/test-logic.mjs
node crawler-course/test-data.mjs
```

都通过再 push，push 到 main 会自动部署到 GitHub Pages。

## 快速开始

环境：Python 3.11+，核心依赖 `fastapi` 和 `httpx`；08_jwt 关卡另需 `pyjwt passlib[bcrypt]`（bcrypt 固定 4.0.1）。

```bash
pip install fastapi httpx "passlib[bcrypt]" bcrypt==4.0.1 pyjwt

# 打开第一关需求
open practice/01_params/TASK.md

# 在 practice/01_params/ 下手写 app.py，然后自测
cd practice/01_params && python check.py
```

ORM 相关关卡需要先起数据库：

```bash
docker compose up -d
```

## 关卡路线

| 关卡 | 知识点 |
|---|---|
| `01_params` | 路径参数 / 查询参数校验 |
| `02_body_model` | Pydantic 请求体 / response_model |
| `03_routers` | APIRouter 与项目结构 |
| `04_errors` | 异常处理 |
| `05_dependencies` | 依赖注入 |
| `06_middleware` | 中间件 / CORS |
| `07_orm` | SQLAlchemy CRUD（MySQL，docker compose） |
| `08_jwt` | JWT 认证 |
| `09_testing` | pytest 测试（测试必须能抓住 bug 才算过） |

闭卷关卡只覆盖 17 课里最适合手写的 9 个核心点，和交互课的对照：

| 交互课 | 闭卷关卡 |
|---|---|
| 第 1 课 参数校验 | `01_params` |
| 第 2 课 请求体与响应模型 | `02_body_model` |
| 第 3 课 路由拆分 | `03_routers` |
| 第 4 课 异常处理 | `04_errors` |
| 第 5 课 依赖注入 | `05_dependencies` |
| 第 6 课 中间件与 CORS | `06_middleware` |
| 第 7 课 SQLAlchemy CRUD | `07_orm` |
| 第 8 课 JWT 认证 | `08_jwt` |
| 第 9 课 pytest 测试 | `09_testing` |
| 第 10 课 完整项目分层架构 | 无关卡，按课搭一个完整项目 |
| 第 11–17 课（上传、表单、响应进阶、后台任务、生命周期、WebSocket、部署） | 无关卡，只在交互课里做题 |

学习流程和优先级见 [practice/README.md](practice/README.md)。
