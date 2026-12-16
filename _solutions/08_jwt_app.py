"""第 8 关参考答案。check.py 全部通过之后再打开，和你的写法逐行对比。

流程：登录换令牌，带令牌访问保护接口。

流程（OAuth2 密码模式，FastAPI 官方推荐教学路径）：
    1. 用户在登录页提交 用户名+密码（表单）
    2. POST /token 校验密码 → 签发 JWT（access_token）
    3. 之后每个请求在 Authorization: Bearer <token> 头里带上令牌
    4. get_current_user 依赖解码并校验 JWT，通过才放行

运行：cd _solutions && uvicorn 08_jwt_app:app --port 3008
依赖：pip install pyjwt "passlib[bcrypt]" python-multipart
"""
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext

# 生产环境从环境变量读，绝不写死在代码里（演示用固定值）
SECRET_KEY = "demo-secret-change-me-0123456789-abcd"  # 32 字节以上，HS256 要求
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 30

app = FastAPI(title="FastAPI JWT 认证")

# OAuth2PasswordBearer：声明"令牌从 /token 获得"。
# 它本身不验证，只负责从 Authorization: Bearer <token> 头里取出令牌字符串；
# /docs 页面因此会出现 Authorize（锁头）按钮
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

# 密码哈希：bcrypt。数据库里只存哈希，绝不存明文（面试常问）
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 模拟用户表：密码存的是哈希
USERS = {
    "alice": {
        "username": "alice",
        "hashed_password": pwd_context.hash("secret123"),
        "role": "admin",
    },
    "bob": {
        "username": "bob",
        "hashed_password": pwd_context.hash("secret456"),
        "role": "user",
    },
}


def create_access_token(username: str) -> str:
    """签发 JWT：payload + 签名 → 三段式字符串（头部.载荷.签名）。"""
    payload = {
        "sub": username,  # subject：令牌属于谁（标准字段）
        "exp": datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES),  # 过期时间
        "iat": datetime.now(timezone.utc),  # 签发时间
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """保护接口的依赖：解码校验 JWT，任何一个环节失败都是 401。"""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效或过期的令牌",
        headers={"WWW-Authenticate": "Bearer"},  # OAuth2 规范要求
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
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


@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    """登录：表单提交用户名+密码（OAuth2 规范要求是表单，不是 JSON）。"""
    user = USERS.get(form.username)
    # 校验失败提示故意写模糊——不暴露"用户存在但密码错"（防用户名枚举）
    if user is None or not pwd_context.verify(form.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    access_token = create_access_token(form.username)
    # token_type: "bearer" 是 OAuth2 规范字段，Swagger 靠它识别
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/me")
def me(user: dict = Depends(get_current_user)):
    """保护接口：不带/带错误令牌 → 401；有效令牌 → 返回当前用户信息。"""
    return {"username": user["username"], "role": user["role"]}
