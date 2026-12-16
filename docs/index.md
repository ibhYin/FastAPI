# FastAPI 闭卷练习教程

一套面试导向的 FastAPI 图文教程。每篇对应一个练习关卡：**原理图 + 代码逐段讲解 + 真实运行截图 + 面试问答**。

配套的闭卷练习（TASK.md + check.py 自动评分）在 [GitHub 仓库](https://github.com/ibhYin/FastAPI) 的 `practice/` 目录。

## 怎么配合使用

推荐的循环是：**看课 → 闭卷写 → 跑 check → 再来读教程**。

- 闭卷练习阶段：别看教程。卡住了先记卡点，check 通过后再回来读，查漏补缺。
- 复习 / 备面试阶段：教程按"原理 → 代码 → 运行效果 → 面试问答"组织，适合快速过一遍。

详细的看课循环见仓库里 [practice/README.md](https://github.com/ibhYin/FastAPI/blob/main/practice/README.md)。

## 目录

| 篇 | 知识点 | 对应练习关卡 |
|---|---|---|
| [01 参数校验](01_params.md) | 路径参数 / 查询参数 / Annotated 校验 | `practice/01_params` |
| [02 请求体与响应模型](02_body_model.md) | Pydantic 模型 / response_model | `practice/02_body_model` |
| [03 路由拆分](03_routers.md) | APIRouter / 项目结构 | `practice/03_routers` |
| [04 异常处理](04_errors.md) | HTTPException / 自定义异常 | `practice/04_errors` |
| [05 依赖注入](05_dependencies.md) | Depends / 复用逻辑 | `practice/05_dependencies` |

## 约定

- 代码示例全部来自仓库的 `demos/` 和 `_solutions/`，可复制可运行。
- 运行截图均来自本地实际运行的服务，环境：Python 3.13 + FastAPI 0.165。
- 本站内容全部原创，欢迎 Star / Fork 自用。
