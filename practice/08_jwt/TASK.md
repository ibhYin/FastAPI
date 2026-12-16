# 第 8 关：JWT 认证（闭卷）

> **规则**：不看视频、不复制、不用 AI。凭记忆写。
> 卡住超过 2 分钟，把卡点记在最后的"卡点记录"里，跳过继续。
> **限时 45 分钟。** 写完运行 `python check.py`。

## 前置准备

```bash
pip install pyjwt "passlib[bcrypt]" python-multipart
```

## 要做的事

在同目录下新建 `app.py`，创建一个 FastAPI 应用（实例必须叫 `app`），实现：

| # | 接口 | 要求 | 响应 |
|---|------|------|------|
| 1 | `POST /token` | **表单**提交 `username`、`password`（OAuth2 规范，不是 JSON）。用户固定：`alice/secret123`、`bob/secret456`。密码比对用 bcrypt 哈希（库里存哈希不存明文） | 200 `{"access_token": <JWT>, "token_type": "bearer"}`；密码错 **401** |
| 2 | `GET /me` | 保护接口：从 `Authorization: Bearer <token>` 取令牌，解码校验 JWT。无令牌 / 令牌伪造 / 令牌过期都是 **401** | 有效令牌返回 `{"username": <名>, "role": <角色>}`（alice 是 `admin`，bob 是 `user`） |

JWT 硬要求：

- payload 至少含 `sub`（用户名）和 `exp`（过期时间，30 分钟后）。
- 用 pyjwt 签发和解码（`jwt.encode` / `jwt.decode`），HS256 即可；SECRET_KEY 定义成变量。
- **脚本会检查**：源码里有 `OAuth2PasswordBearer(`、`jwt.encode` 或 `jwt.decode`、bcrypt 哈希（`CryptContext` 或 `bcrypt`）。有了 `OAuth2PasswordBearer`，/docs 页面才会出现 Authorize 锁头。

## 自测

```bash
cd practice/08_jwt
python check.py
```

## 通过之后

1. **变式**（任选一个，自己改，不用跑 check）
   - 加 `GET /admin` 接口：只允许 `role == "admin"` 的用户访问，否则 403
   - 加刷新令牌接口 `POST /refresh`：拿旧令牌换新令牌
   - 把 SECRET_KEY 改成从环境变量读（提示：pydantic-settings）

2. **口头回答**（像面试一样，说出声，每题 1 分钟内）
   1. JWT 由哪三部分组成？每部分是什么？服务端怎么确信令牌没被篡改？
   2. Session 认证和 JWT 认证的区别？各适合什么场景？
   3. 为什么数据库里存密码哈希而不是明文？bcrypt 相比 MD5/SHA256 好在哪？
   4. 令牌过期了怎么办？access_token 和 refresh_token 的双令牌机制是怎么工作的？
   5. 用户报"令牌被偷了"怎么作废它？JWT 的无状态特性在这里带来什么麻烦？
   6. SECRET_KEY 泄漏会发生什么？应该放在哪里？

3. **对答案**：打开 `../../_solutions/08_jwt_app.py`。

4. **用 AI**：把你的代码和口头答案发给 AI，让它 review 并模拟追问。**到这一步才用 AI。**

## 卡点记录

（第几题、卡在哪、最后怎么解决的）

