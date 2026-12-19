# FastAPI 闭卷练习关卡

一套面试导向的 FastAPI 自测练习。每一关 = `TASK.md`（需求）+ `check.py`（自动评分）。

规则只有一条：**不看任何资料，闭卷手写代码，`python check.py` 全部 ✓ 才算掌握。**

🎮 **主学习线 · 交互式课程**：[FastAPI 交互式教程](https://ibhyin.github.io/FastAPI/fastapi-course/)（源码在 [`fastapi-course/`](fastapi-course/)）——小节知识紧跟题目：单选 / 填空 / 问答 / 代码题，即时判分、进度保存，双击 `index.html` 离线可学

📖 **图文详解版**：<https://ibhyin.github.io/FastAPI/>（原理图 + 代码讲解 + 运行截图 + 面试问答，供深度查阅；闭卷练习阶段别看）

🎮 **姊妹项目 · 交互式 RPC 课程**：[在线学习](https://ibhyin.github.io/FastAPI/rpc-course/)（源码在 [`rpc-course/`](rpc-course/)）——手写 RPC 框架前的必修课，单文件零依赖，双击 `index.html` 离线可学

学习方法（看课循环、变式、面试口头题）见 [practice/README.md](practice/README.md)。

## 目录结构

```
├── practice/        # 练习关卡：NN_xxx/TASK.md + check.py，在这里闭卷写代码
├── _solutions/      # 参考答案：写完并通过 check 之后再看
├── demos/           # 跟课默写的课堂示例及配套检查脚本
└── docker-compose.yml  # 本地 MySQL(3307) + Redis(6380)，ORM 关卡用
```

## 快速开始

环境：Python 3.11+，只需 `fastapi` 和 `httpx`（`check.py` 的全部依赖）。

```bash
pip install fastapi httpx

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

完整路线图和优先级见 [practice/README.md](practice/README.md)。
