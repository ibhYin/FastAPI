"""第 8 关评分脚本。

先在同目录的 app.py 里完成 TASK.md，然后运行：python check.py
全部 ✓ 才算通过。每一行 ✗ 都会写明期望什么、实际得到什么，以及最可能的原因。
"""
import sys
import traceback
import warnings
from pathlib import Path

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

APP_FILE = Path(__file__).with_name("app.py")

if not APP_FILE.exists():
    print(f"没找到 {APP_FILE.name}。先在 {APP_FILE.parent} 下手写 app.py，再运行本脚本。")
    sys.exit(2)

try:
    from app import app
except Exception:
    print("app.py 本身有错误，下面是 Python 的报错（看最后一行）：\n")
    traceback.print_exc(file=sys.stdout)
    sys.exit(2)


def login(client, username, password):
    return client.post("/token", data={"username": username, "password": password})


def main():
    total_failed = 0

    def mark(section, problems):
        nonlocal total_failed
        print(section)
        if problems:
            total_failed += len(problems)
            for line in problems:
                print(f"  ✗ {line}")
        else:
            print("  ✓ 通过")
        print()

    client = TestClient(app)

    def request(method, path, **kwargs):
        try:
            return client.request(method, path, **kwargs)
        except Exception:
            print("服务端抛出了没有处理的异常，traceback：")
            traceback.print_exc(file=sys.stdout)
            return None

    # ---- 第 1 题：登录换令牌 -------------------------------------------
    problems = []
    token = None
    response = request("POST", "/token", data={"username": "alice", "password": "secret123"})
    if response is None:
        problems.append("看上面的 traceback（常见原因：没装 python-multipart，表单参数收不到）。")
    elif response.status_code != 200:
        problems.append(f"正确密码登录期望 200，实际 {response.status_code}")
    else:
        body = response.json()
        token = body.get("access_token")
        if body.get("token_type") != "bearer":
            problems.append(f"token_type 必须是 'bearer'（OAuth2 规范字段），实际 {body.get('token_type')!r}")
        if token and token.count(".") != 2:
            problems.append(f"access_token 应该是三段式 JWT（两 个'.'），实际不像 JWT：{str(token)[:50]}…")

    response = request("POST", "/token", data={"username": "bob", "password": "secret456"})
    if response is None or response.status_code != 200:
        problems.append(f"bob 登录期望 200，实际 {response.status_code if response else '异常'}")

    response = request("POST", "/token", data={"username": "alice", "password": "wrong"})
    if response is None or response.status_code != 401:
        problems.append(f"错误密码期望 401，实际 {response.status_code if response else '异常'}")

    response = request("POST", "/token", data={"username": "ghost", "password": "whatever"})
    if response is None or response.status_code != 401:
        problems.append(f"不存在的用户期望 401，实际 {response.status_code if response else '异常'}")
    mark("第 1 题  POST /token  登录换令牌", problems)

    if token is None:
        print("没拿到令牌，后面的用例无法执行。先修登录。")
        return 1

    # ---- 第 2 题：保护接口 ---------------------------------------------
    problems = []

    response = request("GET", "/me")
    if response is None or response.status_code != 401:
        problems.append(f"不带令牌访问 /me 期望 401，实际 {response.status_code if response else '异常'}")

    response = request("GET", "/me", headers={"Authorization": "Bearer not-a-jwt"})
    if response is None or response.status_code != 401:
        problems.append(f"伪造令牌期望 401，实际 {response.status_code if response else '异常'}")

    tampered = token[:-4] + "aaaa"
    response = request("GET", "/me", headers={"Authorization": f"Bearer {tampered}"})
    if response is None or response.status_code != 401:
        problems.append(f"篡改后的令牌期望 401（签名校验必须失败），"
                        f"实际 {response.status_code if response else '异常'}。确认 decode 用了同一个 SECRET_KEY。")

    response = request("GET", "/me", headers={"Authorization": f"Bearer {token}"})
    if response is None or response.status_code != 200:
        problems.append(f"有效令牌期望 200，实际 {response.status_code if response else '异常'}")
    elif response.json().get("username") != "alice":
        problems.append(f"/me 应返回令牌对应的用户，实际 {response.json()}")

    token_b = login(client, "bob", "secret456").json().get("access_token")
    if token_b:
        response = request("GET", "/me", headers={"Authorization": f"Bearer {token_b}"})
        if response is not None and response.status_code == 200 and response.json().get("username") != "bob":
            problems.append("bob 的令牌查出来的却是别的用户：sub 字段可能写死了。")
    mark("第 2 题  GET /me  保护接口", problems)

    client.close()

    # ---- 代码结构检查 -------------------------------------------------------
    source = APP_FILE.read_text(encoding="utf-8")
    print("代码结构检查")
    structure_problems = []
    if "OAuth2PasswordBearer(" not in source:
        structure_problems.append("没有 OAuth2PasswordBearer：有了它 /docs 才会出现 Authorize 锁头，"
                                  "并且由它从请求头取出令牌字符串。")
    if "jwt.encode" not in source and "jwt.decode" not in source:
        structure_problems.append("没有用 pyjwt 签发/解码令牌（jwt.encode / jwt.decode）。")
    if "CryptContext" not in source and "bcrypt" not in source:
        structure_problems.append("没有 bcrypt 哈希：数据库里只存哈希不存明文。")
    if structure_problems:
        total_failed += len(structure_problems)
        for line in structure_problems:
            print(f"  ✗ {line}")
    else:
        print("  ✓ OAuth2PasswordBearer + pyjwt + bcrypt 都在")
    print()

    if total_failed == 0:
        print("全部通过。接下来做 TASK.md 里「通过之后」的几件事。")
        return 0

    print(f"还差 {total_failed} 处。只回看视频里对应的那一段，改完重新运行 python check.py。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
