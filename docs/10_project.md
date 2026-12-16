# 10 完整项目：分层架构与简历项目

> 这是组装关：不新增知识点，把 01–09 的技能装进一个**能写进简历**的项目结构里。
> 没有配套练习关卡——你自己动手搭，搭完按本篇的清单自检。

## 为什么需要"分层"

关卡代码是单文件：路由函数里既收参数、又写业务逻辑、又直接操作数据库。小项目没问题，但面试官问"用户数怎么算、业务规则改了怎么办"时，单文件项目答不出层级感。

分层的答案：**每层只做一类事，依赖单向向下**。

```mermaid
graph TD
    A["routers/ 路由层<br/>收参数、调依赖、返回响应<br/>（第 01-05、12 关）"] --> B["services/ 业务层<br/>业务规则、组合多个操作<br/>（纯 Python，容易单测）"]
    B --> C["crud/ 数据层<br/>SQLAlchemy 增删改查<br/>（第 07 关）"]
    C --> D[("MySQL")]
    A -.-> E["schemas/ Pydantic 模型<br/>出入参定义（第 02 关）"]
    B -.-> E
```

判断标准：路由函数里**看不到一行 SQL**，业务层**看不到一个 Request 对象**——说明分层是认真的。

## 推荐目录结构

```
bookshelf/                        # 你的简历项目，比如一个图书管理服务
├── app/
│   ├── main.py                   # 组装：include_router、异常处理、中间件（第 03/06 关）
│   ├── core/
│   │   ├── config.py             # Pydantic Settings：SECRET_KEY、DB_URL 从环境变量读（第 15 篇）
│   │   └── security.py           # JWT 签发/校验、密码哈希（第 08 关）
│   ├── models/                   # SQLAlchemy ORM 模型（第 07 关）
│   ├── schemas/                  # Pydantic 出入参模型（第 02 关）
│   ├── crud/                     # 数据库读写，一个资源一个文件
│   ├── services/                 # 业务规则（借书扣库存、超期判断……）
│   ├── routers/                  # APIRouter，按资源分文件 + tags（第 03 关）
│   ├── dependencies.py           # get_db、get_current_user（第 05/08 关）
│   └── exceptions.py             # 业务异常 + exception_handler（第 04 关）
├── tests/                        # pytest：conftest.py + 测试库（第 09 关）
├── alembic/                      # 数据库迁移（第 07 篇 Alembic 节）
├── docker-compose.yml            # 本地 MySQL/Redis
├── Dockerfile                    # 第 17 篇部署
└── requirements.txt
```

不必一次搭全。**最小可辩护版本**：`main.py + routers/ + models/ + schemas/ + crud/ + tests/`，其余在面试追问时说"我知道该放哪"。

## 一个请求的旅程（面试标准叙述）

以 `POST /books/borrow` 为例，背下这条线，面试讲项目时直接用：

1. `JWT` 依赖解析 `Authorization` 头，拿到当前用户（第 08 关）；
2. Pydantic schema 校验请求体（第 02 关）；
3. 路由函数调 `services.borrowing.borrow_book(user_id, book_id)`；
4. 业务层校验"库存 > 0、这本书没被借走"，调 `crud/` 改库存、插借阅记录，一个事务提交；
5. 业务异常（`BusinessError`）被 `exception_handler` 转成 400 + 结构化错误（第 04 关）；
6. 响应经 `response_model` 过滤后返回（第 02 关）；
7. `get_db` 的 finally 关闭 Session（第 07 关）；
8. 测试库里的 pytest 用例全程盯着这套行为（第 09 关）。

## 简历怎么写这个项目

写**做了什么、为什么这么做、结果如何**，不堆名词：

> - 基于 FastAPI + SQLAlchemy 2.0 + MySQL 构建图书管理服务，JWT 认证、RBAC 角色权限，接口覆盖借还书、逾期计算等 12 个业务场景
> - 分层架构（router/service/crud），业务逻辑与数据访问解耦，接口层 pytest 覆盖率 85%
> - Alembic 管理表结构变更；Docker Compose 一键起本地环境；Gunicorn + Uvicorn 部署

三个加分动作：

1. **README 截图 /docs 界面**——证明接口文档规范；
2. **测试跑一遍贴结果**——`pytest` 绿色输出是工程素养的直接证据；
3. **准备一个"为什么"**：为什么选 FastAPI 不选 Flask？（自动文档、类型驱动校验、原生 async）为什么 JWT 不用 Session？（无状态、前后端分离/多端）——这两个问题几乎必问。

## 自检清单

- [ ] 路由函数里没有 SQL，业务层里没有 Request/Response 对象
- [ ] 所有配置走环境变量 / Settings，仓库里没有硬编码密码
- [ ] 密码只存 bcrypt 哈希；JWT 的 SECRET_KEY 在环境变量里
- [ ] 每个接口有测试，`pytest` 全绿
- [ ] `docker compose up` 后按 README 三步内能跑起来
- [ ] /docs 打开整洁：tags 分组、response_model 完整、没有不该出现的字段

## 面试问答

**1. 讲一下你项目的分层？为什么要这么分？**

照"一个请求的旅程"讲。要害是**依赖方向**：router → service → crud，单向向下；schema 是各层之间传递的数据契约。好处：业务规则改了只动 service，换数据库只动 crud，接口格式变化只动 schemas。

**2. 为什么选 FastAPI？（对比 Flask / Django REST framework）**

类型提示驱动的自动校验与文档（Pydantic + /docs）、原生 async 支持高并发 IO 场景、依赖注入优雅解决复用与测试替换。对比：Flask 灵活但校验/文档要自己拼；DRF 全家桶重、同步为主。诚实补充：团队已有 DRF 资产时没必要迁移。

**3. 你的项目怎么保证代码质量？**

pytest 接口测试（TestClient + 独立测试库 + dependency_overrides）、类型注解全量、关键路径异常有统一出口、迁移有回滚脚本。有 CI 的话提一句"push 自动跑测试"。

**4. 项目里最难的点是什么？**

准备一个**具体的**技术故事（如并发借书导致的库存超卖，用 `SELECT ... FOR UPDATE` 行锁解决）。面试官要的是你解决过真问题，而不是"学习成本不高"。
