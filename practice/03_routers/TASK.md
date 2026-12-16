# 第 3 关：APIRouter 与项目结构（闭卷）

> **规则**：不看视频、不复制、不用 AI。凭记忆写。
> 卡住超过 2 分钟，把卡点记在最后的"卡点记录"里，跳过继续。
> **限时 40 分钟。** 写完运行 `python check.py`。

## 要做的事

这一次不是单个文件，而是一个小项目的目录结构。**必须严格按下面的结构来**（脚本按这个位置找文件）：

```
03_routers/
├── app/
│   ├── __init__.py          可以是空文件
│   ├── main.py              只做一件事：创建 FastAPI 实例（必须叫 app）并 include 两个 router
│   └── routers/
│       ├── __init__.py      可以是空文件
│       ├── users.py         APIRouter，prefix="/users"，tags=["users"]
│       └── items.py         APIRouter，prefix="/items"，tags=["items"]
├── TASK.md
└── check.py
```

| # | 接口 | 写在哪个文件 | 要求 | 响应 |
|---|------|------|------|------|
| 1 | `GET /users` | `users.py` | 用户写死：`["alice", "bob"]` | `["alice", "bob"]` |
| 2 | `GET /users/{name}` | `users.py` | 路径参数，str | `{"name": <值>}` |
| 3 | `GET /items` | `items.py` | 商品写死：`{1: "苹果", 2: "香蕉"}` | `[{"id": 1, "name": "苹果"}, {"id": 2, "name": "香蕉"}]` |
| 4 | `GET /items/{item_id}` | `items.py` | 整数路径参数；查不到时 `name` 返回 `"未知商品"` | `{"id": <值>, "name": <值>}` |

- **路由只能写在 `routers/` 下的两个文件里，`main.py` 里不许出现 `@app.get` 之类的路由**（脚本会检查）。
- 路径前缀用 `APIRouter` 的 `prefix` 参数实现，不要把 `/users` 写进每个路由的路径里。
- `/docs` 页面里的分组用 `APIRouter` 的 `tags` 参数实现（脚本会检查）。

## 自测

```bash
cd practice/03_routers
python check.py
```

全部 ✓ 才算通过。有 ✗ 时，每一行 ✗ 都会告诉你期望什么、实际得到什么、最可能的原因。

## 通过之后

1. **变式**（任选一个，自己改，不用跑 check）
   - 再加一个 `routers/orders.py`，带两个接口，并 include 进去
   - 把 `users.py` 里再加一个 `GET /users/me`，想想它和 `GET /users/{name}` 谁应该写在前面、为什么
   - 给 `items.py` 的两个路由各自加一句 `summary="..."`，去 `/docs` 看变化

2. **口头回答**（像面试一样，说出声，每题 1 分钟内）
   1. 为什么要拆分 `APIRouter`？`prefix` 和 `tags` 分别干什么？
   2. `include_router` 到底做了什么？同一个 router 能不能以不同 prefix include 两次？
   3. `GET /users/me` 和 `GET /users/{name}`，谁必须写在前面？写反了会怎样？
   4. 如果让你讲一下"你项目里目录是怎么组织的"，你会怎么讲？

3. **对答案**：打开 `../../_solutions/03_routers/app/`，和你的写法逐行对比，把不一样的地方记下来。

4. **用 AI**：把你的代码和口头答案发给 AI，让它 review 并模拟追问。**到这一步才用 AI。**

## 卡点记录

（第几题、卡在哪、最后怎么解决的）

