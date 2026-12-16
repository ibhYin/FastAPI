# 09 pytest 测试：你的测试也要被"考试"

> 对应练习关卡：`practice/09_testing`（app 是给定的，你为它写测试）
> 代码来源：[_solutions/09_testing_test_app.py](https://github.com/ibhYin/FastAPI/blob/main/_solutions/09_testing_test_app.py)
> 前置依赖：`pip install pytest`

## 这一关解决什么问题

你其实早就见过 pytest + TestClient——**每一关的 check.py 就是这么写的**：不启动服务器，直接调你的 app 验证行为。这一关换你当出题人。

测试的价值不在"跑起来是绿的"，而在**抓得住 bug**。所以这一关的评分方式是两轮考试：

```mermaid
graph LR
    A["你的 test_app.py"] --> B["第 1 轮：对正确 app 跑"]
    B -- 全绿 --> C["第 2 轮：对写坏的 app 跑<br/>（404 变 200、201 变 200、422 放水）"]
    C -- "测试变红（抓到 bug）" --> D["✓ 合格"]
    C -- "仍然全绿" --> E["✗ 不合格：<br/>关键行为没被断言"]
```

只会 `assert response.status_code == 200` 的测试抓不住"该 404 却返回 200"这类 bug——**每一处关键行为都要断言具体状态码**。

## 代码逐段讲解

### 1. 测试的骨架

```python
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_查不存在的商品返回404():
    response = client.get("/items/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "商品不存在"}
```

- pytest 只收集 `test_` 前缀的函数；断言用普通 `assert`，失败时 pytest 会把表达式展开打印。
- **断言要具体**：`== 404` 而不是 `!= 200`；错误响应连 `detail` 一起比。

### 2. 创建 → 201 → 清理，避免测试互相污染

```python
def test_创建商品返回201():
    response = client.post("/items", json={"name": "测试商品", "price": 9.9})
    assert response.status_code == 201
    client.delete(f"/items/{response.json()['id']}")   # 清理现场

def test_删除商品返回204且再查404():
    created = client.post("/items", json={"name": "待删除", "price": 1.0}).json()
    response = client.delete(f"/items/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""                      # 204 没有响应体
    assert client.get(f"/items/{created['id']}").status_code == 404
```

测试的两大纪律：**不依赖执行顺序**（每个测试自建数据）、**用完清理**（不然跑两次就炸）。

### 3. 测需要数据库的接口：dependency_overrides

真实项目的接口连着 MySQL（第 07 关）。测试时绝不能连真实库，标准做法是**用依赖注入替换 get_db**——把测试 Session 指向一个测试数据库：

```python
test_engine = create_engine("sqlite:///./test.db")   # 测试用 SQLite 或独立 MySQL 库
TestingSessionLocal = sessionmaker(bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db   # 关键：偷梁换柱
```

第 05 关学的依赖注入在这里兑现第二重价值：**可测试性**。因为接口是 `Depends(get_db)` 拿连接的，测试才能无痛替换成测试库。

### 4. fixture：消除重复

```python
import pytest

@pytest.fixture
def client():
    return TestClient(app)

def test_示例(client):          # 直接把 fixture 当参数用
    assert client.get("/items").status_code == 200
```

`@pytest.fixture` 标记的函数会被 pytest 自动调用并注入到同名参数里；`yield` 式 fixture 还能做"用完清理"。

## 跑起来是什么样

```bash
cd practice/09_testing
pytest test_app.py -v
```

```text
test_app.py::test_列表接口返回列表 PASSED
test_app.py::test_查存在的商品 PASSED
test_app.py::test_查不存在的商品返回404 PASSED
test_app.py::test_创建商品返回201 PASSED
test_app.py::test_创建商品价格非法返回422 PASSED
test_app.py::test_删除商品返回204且再查404 PASSED
====== 6 passed in 0.42s ======
```

然后是本关独有的第二轮（`python check.py`）：对**写坏的 app**（404 变 200、201 变 200、负价格放水、删除带响应体）跑同样的测试——参考答案能抓出 4 处。

## 面试问答

**1. TestClient 不启动服务器怎么测接口？**

它直接以进程内方式调用 ASGI app（你的 FastAPI 实例），请求/响应走内存，不起端口不占网络。所以测试快、可调试（能打断点）、不需要清理端口。

**2. 单元测试和接口测试的区别？**

单元测试针对函数/类，隔离依赖（mock）；接口测试针对整个 HTTP 行为（本关这种），覆盖"路由→校验→业务→响应"整条链。FastAPI 项目两者都要：业务逻辑下沉后单元测试，接口层用 TestClient 做集成测试。

**3. 怎么测需要数据库的接口？**

三条路线：测试用独立数据库（SQLite 或临时 schema）+ `dependency_overrides` 替换 `get_db`；每个测试事务回滚（不留痕）；或 testcontainers 起临时真实数据库。核心原则：**测试之间互不污染、不碰真实数据**。

**4. 什么是 TDD？好处？**

先写测试（红）→ 写最小实现让测试变绿 → 重构。好处：需求先被翻译成可验证的断言，代码天然可测、返工少。本关"第二轮考试"本质上就是在逼你站在"测试能否抓 bug"的角度思考。

**5. CI 里测试挂了怎么办？**

绿灯才能合并——测试是回归保护网。面试可提：测试分层（单元多、接口少而关键）、失败先看是不是测试本身过时、flaky 测试要隔离修复而不是重跑绕过。

## 练习与下一步

- 闭卷完成 `practice/09_testing/TASK.md` 的 6 个场景，`python check.py` 两轮全过
- 下一站：**10 完整项目分层架构**——把 01–09 的全部技能组装成一个能写进简历的项目
