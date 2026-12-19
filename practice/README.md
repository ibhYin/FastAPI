# FastAPI 练习：闭卷检查点

每一关对应一个知识点。流程固定：看课 → 闭卷写 → 跑 check → 对答案。
"掌握没掌握"只看一个标准：**不看任何资料，`python check.py` 能不能全部通过。**

## 每一节的看课循环

| 步骤 | 做法 | 时间 |
|---|---|---|
| 1 预测 | 按播放前，看标题，一句话写下"我猜这节讲什么、怎么实现" | 30 秒 |
| 2 只看不敲 | 1.25–1.5 倍速看完，**全程不打开编辑器** | 视频长度 |
| 3 闭卷默写 | 关视频，新建空文件，凭记忆写。卡住超过 2 分钟就记下卡点、跳过 | ≈ 视频长度 |
| 4 跑检查 | `python check.py` → 通过 = 掌握；失败 = 失败那一行就是你的具体缺口 | 1 分钟 |
| 5 精准回看 | 只回到视频里对应缺口的那一段，修完重跑 | 按需 |
| 6 变式 | 自己改一个需求（如把 `ge=0` 改成 18–120，或加默认值） | 5 分钟 |
| 7 讲出来 | 对着 TASK.md 里的面试题，像面试一样口头回答 | 5 分钟 |

## 两条硬规则

- 动手时间 ≥ 看课时间。做不到，说明看太快了。
- 第 3、4 步**不复制、不让 AI 写**。AI（包括 ZCode）只在第 4 步出结果之后用：解释、review、当模拟面试官。

> 交互式课程（<https://ibhyin.github.io/FastAPI/fastapi-course/>）供第 5 步之后的复习和备面试用，**闭卷练习阶段别看**。

## 检查点怎么用

1. 打开 `NN_xxx/TASK.md`，读需求。
2. 闭卷写 `NN_xxx/app.py`。
3. 运行 `cd NN_xxx && python check.py`。
4. 全 ✓ → 做变式、口头答面试题 → 再看 `_solutions/` 里的参考答案。
5. 有 ✗ → 只回看视频里对应的那一段，改完重跑。

## 环境

固定用**一个** Python 环境，不要今天用一个明天用另一个。推荐 conda 的 `interview`
（Python 3.13，FastAPI 0.165.0）。`check.py` 只依赖 fastapi 和 httpx。

VS Code 里选择解释器：`Cmd+Shift+P` → `Python: Select Interpreter` → 选 `interview`。

## 路线图（1 个月，面试导向）

| 关卡 | 知识点 | 优先级 | 周 | 状态 |
|---|---|---|---|---|
| `01_params` | 路径参数 / 查询参数校验 | 必学 | 第 1 周 | 已建 |
| `02_body_model` | Pydantic 请求体 / response_model | 必学 | 第 1 周 | 已建 |
| `03_routers` | APIRouter 与项目结构 | 必学 | 第 1 周 | 已建 |
| `04_errors` | 异常处理 | 必学 | 第 1 周 | 已建 |
| `05_dependencies` | 依赖注入 | 必学 | 第 1 周 | 已建 |
| `06_middleware` | 中间件 / CORS | 必学 | 第 2 周 | 已建 |
| `07_orm` | SQLAlchemy CRUD（需 docker compose 起 MySQL） | 必学 | 第 2 周 | 已建 |
| `08_jwt` | JWT 认证（pip install pyjwt passlib[bcrypt]） | 必学 | 第 2 周 | 已建 |
| `09_testing` | pytest 测试（两轮考试：测试要能抓 bug） | 应学 | 第 3 周 | 已建 |
| 10 | 完整项目（简历用，无关卡） | 必做 | 第 3–4 周 | 按教程搭建 |

第 1–9 关已经建好（`_solutions/07_orm/` 是 SQLAlchemy 课程的跟课示例）。
**按顺序做，别提前翻 `_solutions/`。**

> 这个顺序按 FastAPI 的标准学习路径排，和课程章节未必一一对应。
> 把课程目录贴给 AI，可以按真实章节重排。
