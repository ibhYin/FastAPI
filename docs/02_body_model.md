# 02 请求体与响应模型：Pydantic 入场

> 对应练习关卡：`practice/02_body_model`
> 代码来源：[_solutions/02_body_model_app.py](https://github.com/ibhYin/FastAPI/blob/main/_solutions/02_body_model_app.py)

## 这一关解决什么问题

上一关的参数都挂在 URL 上，只适合简单的过滤条件。两个新问题：

1. **复杂数据**（商品有名字、价格、标签列表）往 `?` 后面塞又长又脆，规范做法是放 **JSON body**。
2. **收发不对称**：创建商品时前端要提交成本价 `cost`，但返回时绝不能把成本暴露出去。

FastAPI 的答案：用 **Pydantic 模型**声明"收什么"和"发什么"，两个模型分开。

## 原理：一个请求的完整旅程

```mermaid
graph LR
    A["POST /products<br/>JSON body"] --> B["ProductIn 校验<br/>Field 约束"]
    B -- 失败 --> F["422 loc: body.price"]
    B -- 通过 --> C["路由函数<br/>model_dump + 分配 id"]
    C --> D["response_model=ProductOut<br/>逐字段过滤"]
    D --> E["201 JSON<br/>没有 cost"]
```

两个关键点：

- 入参按 `ProductIn` 校验，缺字段、类型错、违反约束都是 422——和上一关同一套机制，只是 `loc` 从 `["query", ...]` 变成了 `["body", ...]`。
- 出参经过 `response_model` **再过一道安检**：`ProductOut` 里没有 `cost`，所以它永远出不去。

## 代码逐段讲解

### 1. 两个模型分开

```python
from pydantic import BaseModel, Field

class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price: float = Field(gt=0)
    cost: float = Field(ge=0)
    tags: list[str] = []
```

`BaseModel` 子类就是请求体模型；`Field(...)` 给每个字段挂约束（上一关的 `Query(ge=0)` 换成了这里的 `Field(gt=0)`，角色一样）。`tags` 有默认值 `[]`，所以是可选字段。

### 2. 出参模型："安检门"

```python
class ProductOut(BaseModel):
    id: int
    name: str
    price: float
    tags: list[str]
```

和 `ProductIn` 的差别就一处：**没有 `cost`**。这不是疏忽，是安全设计。

### 3. 路由：声明 status_code 和 response_model

```python
@app.post("/products", status_code=201, response_model=ProductOut)
def create_product(product: ProductIn):
    data = product.model_dump()          # 模型对象 → dict
    data["id"] = len(products) + 1       # 模拟数据库自增 id
    products.append(data)
    return data                          # dict 会被 ProductOut 过滤后再输出
```

- `product: ProductIn`——参数类型是 Pydantic 模型，FastAPI 自动把请求 JSON body 按它校验。
- `status_code=201`——创建成功用 201 Created，语义比 200 准确。
- `response_model=ProductOut`——返回的 dict 先经过它过滤，`cost` 在这里被拦下。

`GET /products` 同理：`response_model=list[ProductOut]` 过滤整个列表。

## 运行效果

启动：

```bash
cd _solutions
uvicorn 02_body_model_app:app --port 3002
```

/docs 页面的 **Schemas 区**会自动列出 `ProductIn` 和 `ProductOut` 两个模型——这也是 API 文档的一部分：

![/docs 界面：GET/POST 接口与两个数据模型](images/02_swagger.png)

POST 一条真实数据（name=苹果, price=5.5, cost=2.0），返回 **201**。注意响应里**没有 `cost`**——`response_model` 把它过滤掉了：

![Try it out 创建商品：请求体带 cost，响应体没有 cost](images/02_post_201.png)

把 `price` 改成 `-1` 再发，FastAPI 返回 422。和上一关对比 `loc`：从 `["query", "age"]` 变成了 `["body", "price"]`——它告诉你错在**请求体的哪个字段**：

![POST 校验失败：422 与 loc: body.price](images/02_post_422.png)

对应的响应体：

```json
{
  "detail": [
    {
      "type": "greater_than",
      "loc": ["body", "price"],
      "msg": "Input should be greater than 0",
      "input": -1,
      "ctx": { "gt": 0.0 }
    }
  ]
}
```

一个有意思的对比：上一关给查询参数填非法值时 Swagger UI 会在浏览器端拦截（请求发不出去）；**请求体的校验 Swagger 不拦**，非法 body 会真的发到服务端、由 FastAPI 返回 422。所以请求体的 422 在 /docs 里就能直接看到。

## 面试问答

**1. 入参模型和出参模型为什么要分开？`response_model` 起什么作用？**

职责不同：入参模型声明"我接受什么"，可以包含不该返回的字段（如 `cost`）；出参模型声明"我承诺给什么"。`response_model` 用出参模型对返回值逐字段过滤——就算路由函数不小心把 `cost` 塞进返回 dict，它也出不去。这是白名单机制，防敏感字段泄露。

**2. `status_code=201` 不写会怎样？201 和 200 的区别？**

不写就返回默认的 200，功能上没错，但语义不准。200 = 请求成功（一般用于查询）；201 = Created，资源已创建，规范上响应还应携带新资源（FastAPI 默认就返回它）。

**3. 请求体校验失败时 FastAPI 返回什么？`loc` 能告诉你什么？**

422 + `detail` 数组。`loc` 是错误定位链，请求体错误形如 `["body", "price"]`：第一项是来源（body），后面是字段路径——嵌套模型里会更长，如 `["body", "items", 0, "name"]`（列表第 0 项的 name 字段）。

**4. 数据存在内存的列表里，服务重启后会怎样？怎么解决？**

全部丢失。生产环境要持久化：数据库（SQLAlchemy，第 07 关），或至少写文件。面试时能主动说出"内存存储只适合演示/原型"是加分项。

**5. `tags: list[str] = []` 这样写默认值有什么要注意的？**

Pydantic 会为每次校验做深拷贝，模型字段写 `= []` 是安全的。但**普通 Python 函数**的默认参数 `def f(x=[])` 是所有调用共享同一个列表（可变默认值大坑）。面试官往往用这题引你主动区分两个场景。

## 练习与下一步

- 闭卷完成 `practice/02_body_model/TASK.md` 的 4 道题，`python check.py` 全 ✓
- 下一关：**03 路由拆分**（APIRouter 与项目结构）——单文件写不下去了怎么办
