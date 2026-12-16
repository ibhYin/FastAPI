"""第 6 关评分脚本。

先在同目录的 app.py 里完成 TASK.md 的题目，然后运行：python check.py
全部 ✓ 才算通过。每一行 ✗ 都会写明期望什么、实际得到什么，以及最可能的原因。
"""
import sys
import traceback
import warnings
from pathlib import Path

with warnings.catch_warnings():
    # 新版 Starlette 会提示把 httpx 换成 httpx2，与本脚本无关，不让它干扰输出。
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

ALLOWED_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")
NEWS = [{"id": 1, "title": "新闻一"}, {"id": 2, "title": "新闻二"}]

SECTIONS = {
    "news": "第 1 题  GET /news  基本接口",
    "timing": "第 2 题  计时中间件  X-Process-Time 响应头",
    "cors_allow": "第 3 题  CORS  允许的来源放行（含预检 OPTIONS）",
    "cors_deny": "第 3 题  CORS  未允许的来源不放行",
}


def main():
    total_failed = 0

    def mark(section, problems):
        nonlocal total_failed
        print(SECTIONS[section])
        if problems:
            total_failed += len(problems)
            for line in problems:
                print(f"  ✗ {line}")
        else:
            print("  ✓ 通过")
        print()

    with TestClient(app) as client:
        # ---- 第 1 题：基本接口 -------------------------------------------
        problems = []
        try:
            response = client.get("/news")
            if response.status_code != 200:
                problems.append(f"GET /news 期望 200，实际 {response.status_code}。检查路径和方法。")
            elif response.json() != NEWS:
                problems.append(f"响应内容不对：期望 {NEWS}，实际 {response.json()}")
        except Exception:
            print("服务端抛出了没有处理的异常，traceback：")
            traceback.print_exc(file=sys.stdout)
            problems.append("看上面 traceback 定位你的代码。")
        mark("news", problems)

        # ---- 第 2 题：计时中间件 ------------------------------------------
        problems = []
        try:
            value = client.get("/news").headers.get("x-process-time")
            if value is None:
                problems.append("响应头里没有 X-Process-Time。检查计时中间件：每个响应都要设置它。")
            elif not _is_float(value):
                problems.append(f"X-Process-Time 应该是毫秒数字符串（如 0.42），实际 {value!r}。")
            elif client.get("/news").headers.get("x-process-time") is None:
                problems.append("第一次请求有 X-Process-Time，第二次没了：中间件是不是只处理了某个分支？")
        except Exception:
            problems.append(f"请求出错：{sys.exc_info()[1]}")
        mark("timing", problems)

        # ---- 第 3 题：CORS 允许的来源 ---------------------------------------
        problems = []
        try:
            for origin in ALLOWED_ORIGINS:
                aco = client.get("/news", headers={"Origin": origin}).headers.get("access-control-allow-origin")
                if aco != origin:
                    problems.append(f"GET /news 带 Origin: {origin} 时，"
                                    f"access-control-allow-origin 应为 {origin}，实际 {aco}。检查 allow_origins 白名单。")

            preflight_headers = {"Origin": ALLOWED_ORIGINS[0], "Access-Control-Request-Method": "GET"}
            resp = client.options("/news", headers=preflight_headers)
            aco = resp.headers.get("access-control-allow-origin")
            if aco != ALLOWED_ORIGINS[0]:
                problems.append(f"预检请求（OPTIONS）应返回 access-control-allow-origin={ALLOWED_ORIGINS[0]}，"
                                f"实际 {aco}。确认 CORSMiddleware 是用 add_middleware 挂上的——它会自动处理预检。")
        except Exception:
            problems.append(f"请求出错：{sys.exc_info()[1]}")
        mark("cors_allow", problems)

        # ---- 第 3 题：CORS 未允许的来源 --------------------------------------
        problems = []
        try:
            aco = client.get("/news", headers={"Origin": "http://evil.com"}).headers.get("access-control-allow-origin")
            if aco:
                problems.append(f"未允许的来源 http://evil.com 也拿到了 access-control-allow-origin: {aco}。"
                                "白名单没生效：是不是写成了 ['*']，或者来源拼错了？")

            resp = client.options("/news", headers={"Origin": "http://evil.com", "Access-Control-Request-Method": "GET"})
            if resp.headers.get("access-control-allow-origin"):
                problems.append(f"未允许来源的预检请求也放行了（拿到 {resp.headers.get('access-control-allow-origin')}）。检查 allow_origins。")
        except Exception:
            problems.append(f"请求出错：{sys.exc_info()[1]}")
        mark("cors_deny", problems)

    # ---- 代码结构检查 ----------------------------------------------------
    source = APP_FILE.read_text(encoding="utf-8")
    print("代码结构检查")
    structure_problems = []
    if not ("middleware" in source.lower() and "call_next" in source):
        structure_problems.append("没有找到计时中间件：需要 @app.middleware(\"http\") 或 BaseHTTPMiddleware，并且调用 call_next。")
    if not ("CORSMiddleware" in source and "add_middleware" in source):
        structure_problems.append("没有用 add_middleware 挂载 CORSMiddleware。")
    if "allow_origins" not in source:
        structure_problems.append("没有配置 allow_origins 白名单。")
    elif '"*"' in source.split("allow_origins")[1].split("]")[0]:
        structure_problems.append("allow_origins 用了 ['*']：TASK.md 要求写明具体来源。")

    if structure_problems:
        total_failed += len(structure_problems)
        for line in structure_problems:
            print(f"  ✗ {line}")
    else:
        print("  ✓ 中间件与 CORS 的代码结构都在")
    print()

    if total_failed == 0:
        print("全部通过。接下来做 TASK.md 里「通过之后」的几件事。")
        return 0

    print(f"还差 {total_failed} 处。只回看视频里对应的那一段，改完重新运行 python check.py。")
    return 1


def _is_float(value):
    try:
        float(value)
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    sys.exit(main())
