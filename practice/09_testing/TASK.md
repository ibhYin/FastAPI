# 第 9 关：pytest 测试（闭卷）

> **规则**：不看视频、不复制、不用 AI。凭记忆写。`app.py` 是**给定**的，不许改。
> 卡住超过 2 分钟，把卡点记在最后的"卡点记录"里，跳过继续。
> **限时 45 分钟。** 写完运行 `python check.py`。

## 前置准备

```bash
pip install pytest
```

同目录的 `app.py` 是给定应用（4 个接口：列表 / 详情 / 创建 / 删除）。你的任务：**为它写测试**，文件必须叫 `test_app.py`。

## 要做的事

用 pytest + TestClient 覆盖下面全部场景（每条至少一个测试函数，函数名以 `test_` 开头）：

| # | 场景 | 断言要点 |
|---|------|---------|
| 1 | `GET /items` | 200，返回 list |
| 2 | `GET /items/1` 存在 | 200，`name == "苹果"` |
| 3 | `GET /items/999` 不存在 | **404** |
| 4 | `POST /items` 合法 | **201**，响应含自增 `id` |
| 5 | `POST /items` 价格非法（`price: -1`） | **422** |
| 6 | `DELETE /items/1` | **204**，无响应体；**再查 `GET /items/1` 变 404** |

写测试的套路（TestClient 你早就见过——每关的 check.py 就是这么写的）：

```python
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_列表接口返回列表():
    response = client.get("/items")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

**这一关的独特评分方式**：除了"测试要全绿"，check.py 还会把一个**故意写坏了的 app** 悄悄换给你的测试跑一遍——**你的测试必须让坏 app 挂掉**。全绿但抓不住 bug 的测试（比如只写了 `assert True`），会被判为不合格。测试的写坏点对应上面 3、4、5、6 条的关键状态码。

## 自测

```bash
cd practice/09_testing
python check.py
```

check.py 会跑两轮：正确 app 上全绿 + 坏 app 上能抓出错误，才算通过。

## 通过之后

1. **变式**（任选一个，自己改，不用跑 check）
   - 给第 4 题的测试加断言：响应里的 `price` 等于请求里的值
   - 用 pytest 的 fixture 消除重复的 `client = TestClient(app)`（提示：`@pytest.fixture` + yield）
   - 给 `app.py` 加一个"id 不存在时 DELETE 返回 404"的需求，先写测试（红）再实现（绿）——体验一次 TDD

2. **口头回答**（像面试一样，说出声，每题 1 分钟内）
   1. TestClient 是怎么在不启动服务器的情况下测接口的？
   2. 单元测试和接口测试（集成测试）的区别？你写的这些属于哪种？
   3. pytest 的 assert 为什么不用 self.assertEqual？fixture 是干什么的？
   4. 怎么测一个需要数据库的接口？测试怎么避免污染真实数据？
   5. "先写测试再写代码"（TDD）的流程和好处是什么？

3. **对答案**：打开 `../../_solutions/09_testing_test_app.py`。

4. **用 AI**：把你的测试和口头答案发给 AI，让它 review 并模拟追问。**到这一步才用 AI。**

## 卡点记录

（第几题、卡在哪、最后怎么解决的）

