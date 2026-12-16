# 08 JWT 认证：登录、令牌与保护接口

> 对应练习关卡：`practice/08_jwt`
> 代码来源：[demos/08_jwt_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/08_jwt_demo.py)
> 前置依赖：`pip install pyjwt "passlib[bcrypt]" python-multipart`

## 这一关解决什么问题

HTTP 是无状态的：服务器不记得"上一个请求是谁发的"。保护接口（比如 `/me`）就要回答两个问题：

1. **你是谁**——登录时验证身份，发一个凭证；
2. **怎么证明还是你**——之后的每个请求带上这个凭证。

JWT（JSON Web Token）是最常用的凭证方案：登录成功后服务端签发一个**签名过的字符串**，客户端每个请求带在 `Authorization: Bearer <token>` 头里，服务端验签即可确认身份——**不需要在服务端存 session**。

完整流程（OAuth2 密码模式）：

```mermaid
graph TD
    A["1. POST /token<br/>表单：username + password"] --> B{"bcrypt 比对哈希"}
    B -- 失败 --> C["401 用户名或密码错误"]
    B -- 通过 --> D["2. 签发 JWT<br/>payload: sub + exp"]
    D --> E["3. 请求带 Authorization: Bearer &lt;token&gt;"]
    E --> F{"jwt.decode 验签 + 查过期"}
    F -- 失败 --> G["401 无效或过期的令牌"]
    F -- 通过 --> H["4. 路由函数拿到当前用户"]
```

## 代码逐段讲解

### 1. 三个全局件

```python
SECRET_KEY = "demo-secret-change-me-0123456789-abcd"  # 生产环境从环境变量读！
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
```

- `OAuth2PasswordBearer(tokenUrl="/token")`：一个依赖工厂。它做的事只有一件——从请求头取出 Bearer 令牌字符串；没有就 401。`tokenUrl` 告诉 Swagger "令牌从哪来"，于是 **/docs 页面出现 Authorize 锁头**。
- `CryptContext(schemes=["bcrypt"])`：密码哈希器。**数据库只存哈希**，登录时用 `verify()` 比对，连"原密码"都不经过服务器内存的明文比较。

### 2. 登录：表单 + 哈希比对 + 签发

```python
@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = USERS.get(form.username)
    if user is None or not pwd_context.verify(form.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    payload = {
        "sub": form.username,                                            # 令牌属于谁
        "exp": datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),                               # 签发时间
    }
    return {"access_token": jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM),
            "token_type": "bearer"}     # OAuth2 规范字段，Swagger 靠它识别
```

三个规范细节：

- 参数用 `OAuth2PasswordRequestForm`——**表单**（`application/x-www-form-urlencoded`），不是 JSON。这是 OAuth2 密码模式的规定，Swagger 的 Authorize 对话框也按表单发。
- 错误提示故意模糊：不区分"用户不存在"和"密码错误"，防止攻击者枚举有效用户名。
- `exp` 声明过期时间（30 分钟后），`jwt.decode` 时会**自动检查**，过期直接抛 `ExpiredSignatureError`。

### 3. 保护接口：一个依赖搞定

```python
def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_error = HTTPException(
        status_code=401, detail="无效或过期的令牌",
        headers={"WWW-Authenticate": "Bearer"},   # OAuth2 规范要求带上
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_error
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="令牌已过期，请重新登录") from None
    except jwt.InvalidTokenError:
        raise credentials_error from None

    user = USERS.get(username)
    if user is None:
        raise credentials_error
    return user

@app.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {"username": user["username"], "role": user["role"]}
```

依赖链：`me → Depends(get_current_user) → Depends(oauth2_scheme)`。任何要登录才能访问的接口，声明 `Depends(get_current_user)` 即可——和第 05 关的复用思想一脉相承。

验签的原理：JWT 第三段是签名（前两段 + SECRET_KEY 算出的 HMAC）。攻击者改了 payload（哪怕只改一个字母），签名就对不上，`jwt.decode` 直接抛 `InvalidTokenError`。

## 运行效果

```bash
cd demos
uvicorn 08_jwt_demo:app --port 3008
```

因为用了 `OAuth2PasswordBearer`，/docs 右上角出现 **Authorize 锁头**。点开填入 alice / secret123：

![Authorize 对话框：OAuth2 password 流程](images/08_authorize.png)

授权后再访问 `/me`，Swagger 自动在每个请求头里带上令牌（看 curl 一栏的 `Authorization: Bearer eyJ...`）：

![授权后访问 /me：200 返回当前用户](images/08_me_200.png)

没授权（或令牌错）时同一个接口是 401：

```bash
$ curl -s http://127.0.0.1:3008/me -o /dev/null -w "%{http_code}\n"
401
$ curl -s -X POST http://127.0.0.1:3008/token -d "username=alice&password=wrong" -o /dev/null -w "%{http_code}\n"
401
```

## JWT 三段式长什么样

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9   ← 头部：算法（base64）
.eyJzdWIiOiJhbGljZSIsImV4cCI6...}      ← 载荷：sub、exp 等（base64，可解码可读！）
.9YThJw_ljHpjLMlqpiiIdY7ZtU0jCNrYYYfFjjz2ikM   ← 签名：防篡改
```

**载荷只是 base64 编码，不是加密**——任何人拿到令牌都能读出 `sub`。所以 JWT 里绝不能放密码等敏感信息；防的是"篡改"（签名），不是"偷看"。

## 面试问答

**1. JWT 由哪三部分组成？服务端怎么确信令牌没被篡改？**

头部（算法）、载荷（claims）、签名。前两段 base64 编码拼接后，用 SECRET_KEY 算出 HMAC 签名作为第三段。验签时重新计算比对——改任何一字节签名都不匹配。注意载荷可解码可读，防篡改不防偷看。

**2. Session 认证和 JWT 认证的区别？**

Session：状态在服务端（内存/Redis），客户端只带 session_id，可随时踢人。JWT：状态在令牌里，服务端无状态、天然适合分布式和跨服务，但**签发后无法主动作废**（除非维护黑名单，又变回有状态）。短生命周期 + refresh_token 是常见的折中。

**3. 为什么存哈希不存明文？bcrypt 好在哪？**

拖库时攻击者拿不到原密码。bcrypt 自带随机盐（同密码每次哈希不同，防彩虹表）且**故意慢**（可调 cost），暴力破解成本高；MD5/SHA256 是为"快"设计的，不适合存密码。

**4. 令牌过期怎么办？双令牌机制？**

access_token 生命周期短（30 分钟～2 小时），过期后用长期（几天～几周）的 refresh_token 换新的 access_token。refresh_token 只在换发接口出现一次，泄露面小；还能在 refresh 时做吊销检查。

**5. 怎么作废一个已签发的 JWT？**

JWT 无状态，天生"签了就有效"。方案：① 短 exp 自然过期；② 服务端维护黑名单（Redis 存被拉黑的 jti，等于局部回到有状态）；③ 改用户密码时换 SECRET_KEY 会踢掉所有人（粗粒度）。面试答出"无状态与可吊销的矛盾"就是加分。

**6. SECRET_KEY 泄漏会怎样？放哪？**

任何人可签发任意身份的合法令牌，等于认证体系全裸。放环境变量/密钥管理服务，**绝不提交到代码仓库**；泄漏后轮换密钥（代价是所有人重新登录）。

## 练习与下一步

- 闭卷完成 `practice/08_jwt/TASK.md` 的 2 道题，`python check.py` 全 ✓
- 下一关：**09 pytest 测试**——其实你已经见过它了：每一关的 check.py 就是 TestClient 写的
