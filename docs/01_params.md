# 01 参数校验：路径参数与查询参数

> 对应练习关卡：`practice/01_params`（闭卷写，`python check.py` 自测）
> 代码来源：[demos/01_params_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/01_params_demo.py)

## 这一关解决什么问题

不用框架时，参数校验要自己写：

```python
# 手写校验：一个参数四段代码
raw = request.args.get("age")       # 拿到的是字符串，或者 None
if raw is None:
    return {"error": "缺少 age"}, 400
try:
    age = int(raw)                  # "abc" 会在这里炸
except ValueError:
    return {"error": "age 必须是整数"}, 400
if age < 0:
    return {"error": "age 不能为负"}, 400
```

FastAPI 的做法是把校验**声明**在参数类型上，框架负责执行：

```python
age: Annotated[int, Query(ge=0)]
```

这一行 = 取值 + 类型转换 + 校验 + 失败自动返回 422。你写的函数只处理合法数据。

## 原理：一个请求进来发生了什么

```mermaid
graph LR
    A["GET /users?age=..."] --> B["FastAPI 读函数签名"]
    B --> C{"类型转换 int(...)"}
    C -- 失败 --> F["422 type: int_parsing"]
    C -- 成功 --> D{"约束校验 ge=0"}
    D -- 失败 --> G["422 type: greater_than_equal"]
    D -- 通过 --> H["路由函数执行<br/>age 已是真正的 int"]
    H --> I["200 JSON"]
```

两个关键点：

- **类型转换在约束校验之前**。`"abc"` 活不到 `ge=0` 那一步。
- 校验失败时请求**不会进入**你的路由函数。

## 代码逐段讲解

### 1. 查询参数：`?age=18`

```python
from typing import Annotated
from fastapi import FastAPI, Query

app = FastAPI(title="FastAPI 类型提示与验证")

@app.get("/users")
def get_users(age: Annotated[int, Query(ge=0, description="年龄，必须大于或等于 0")]):
    return {"age": age}
```

拆开看 `Annotated[int, Query(ge=0)]` 的每一部分：

| 部分 | 作用 |
|---|---|
| `int` | 类型声明。FastAPI 把 `"18"` 转成 `18`，转不动就 422 |
| `Annotated[...]` | Python 标准语法：给类型提示附加元数据，FastAPI 从这里读规则 |
| `Query(ge=0)` | 元数据本体：来源是查询串，且必须 ≥ 0。`description` 显示在 /docs |
| 无默认值 | `age` 必填，不传就 422（`type: missing`） |

注意：就算不写 `Query()`，`age: int` 也是查询参数；写 `Query(ge=0)` 是为了挂校验规则。

### 2. 路径参数：数字范围

```python
@app.get("/news/categories/id/{category_id}")
def get_category_by_id(category_id: Annotated[int, Path(ge=1, le=100)]):
    return {"category_id": category_id}
```

和查询参数唯一的区别：参数名与路径里的 `{category_id}` 对上，FastAPI 就从**路径**取值。`ge=1, le=100` 表示 1–100，越界返回 422。

`Query` 还是 `Path`？看值从哪来：URL 里 `?` 后面的用 `Query`，路径占位符用 `Path`。

### 3. 字符串长度

```python
@app.get("/news/categories/name/{category_name}")
def get_category_by_name(category_name: Annotated[str, Path(min_length=2, max_length=10)]):
    return {"category_name": category_name}
```

`min_length` / `max_length` 是 Pydantic 的字符串约束，校验的是**字符数**（`"体育"` 算 2 个字符）。

## 运行效果

启动：

```bash
cd demos
uvicorn 01_params_demo:app --port 3001
```

打开 <http://127.0.0.1:3001/docs>。这是 FastAPI 自动生成的交互文档，参数约束直接可见：

![/docs 界面：三个接口和参数约束](images/01_swagger.png)

点 Try it out，填 `age=18` 执行，拿到 200：

![Try it out 成功：请求 URL、curl 命令和响应体](images/01_try_200.png)

一个值得面试讲的细节：填 `-1` 时**请求根本不会发出去**——Swagger UI 在浏览器端先拦了：

![Swagger UI 客户端拦截非法参数：粉色警告框](images/01_client_blocked.png)

Swagger UI 的拦截是文档工具的行为，真正的 API 行为要看服务端。用 curl 直接打：

```bash
curl -s "http://127.0.0.1:3001/users?age=abc"
```

FastAPI 返回 422，响应体：

```json
{
  "detail": [
    {
      "type": "int_parsing",
      "loc": ["query", "age"],
      "msg": "Input should be a valid integer, unable to parse string as an integer",
      "input": "abc"
    }
  ]
}
```

这个响应值得逐字段读，排查 422 全靠它：

| 字段 | 值 | 含义 |
|---|---|---|
| `loc` | `["query", "age"]` | **哪里**出错：来源（query / path / body）+ 参数名 |
| `type` | `int_parsing` | **哪种**错：类型转换失败。缺参数是 `missing`，越界是 `greater_than_equal` |
| `input` | `"abc"` | 收到的原始值 |

## 面试问答

（每题 1 分钟内，说出声）

**1. 路径参数和查询参数有什么区别？各举一个该用它的场景。**

路径参数标识**资源本身**（`/products/42` 的 42 定位哪个商品）；查询参数修饰**怎么取**（`?min_price=10` 是过滤条件）。技术上：前者是 URL 路径的一部分，后者在 `?` 后面。FastAPI 里靠参数名与路径占位符对应（路径参数）、或加 `Query()`（查询参数）来区分。

**2. `Annotated[int, Query(ge=1, le=100)]` 每部分的作用？把 `Query(ge=1, le=100)` 去掉会怎样？**

`int` 负责类型转换；`Annotated` 是"类型 + 元数据"的标准语法；`Query(ge=1, le=100)` 挂来源和范围校验。去掉后接口仍工作（`age: int` 就足以生成查询参数），但**没有任何范围约束**，`?age=99999` 也返回 200。

**3. 校验失败时 FastAPI 返回什么？响应体大概长什么样？**

422（Unprocessable Entity），`detail` 数组，每项含 `loc`（错在哪）、`type`（错哪种）、`msg`（可读信息）、`input`（原始值）。请求不会进入路由函数。

**4. 必填参数和可选参数在代码上怎么区分？默认值是谁给的？**

看有无默认值：`age: int` 必填；`limit: int = 10` 可选，默认 10；`tag: str | None = None` 可选且可为 null。默认值写在函数签名里，由 FastAPI 在参数缺失时使用——不是路由函数里判断的。

**5. 第 5 题里 `tag` 的类型应该写成什么？"没传"的时候它的值是什么？**

`str | None = None`。没传时值是 `None`。只写 `= None` 不写 `| None` 虽然能跑，但类型上自相矛盾（声明是 `str`，实际可能是 `None`）；`str | None` 让类型检查器和 FastAPI 都知道 null 是合法值。等价旧写法：`Optional[str] = None`。

## 练习与下一步

- 闭卷完成 `practice/01_params/TASK.md` 的 5 道题，`python check.py` 全 ✓
- 通过后对照 `_solutions/01_params_app.py`，逐行比差异
- 下一关：**[02 请求体与响应模型](02_body_model.md)**——从 URL 参数进阶到 JSON body，`loc` 里会开始出现 `body`
