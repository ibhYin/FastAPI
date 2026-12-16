"""第 5 关评分脚本。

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


def GET(path, status, json=None, loc=None, label=None):
    return {"method": "GET", "path": path, "body": None, "status": status,
            "json": json, "loc": loc, "label": label or f"GET {path}"}


# ---- 用例 -------------------------------------------------------------
# 用例按书写顺序执行。
#   GET(路径, 期望状态码, 期望响应 JSON, 报错位置)
# 期望响应为 None 表示不检查响应内容；报错位置为 None 表示不检查。
TASKS = [
    (
        "第 1 题  GET /products  分页依赖",
        [
            GET("/products", 200, {"page": 1, "size": 10, "items": [f"商品{i}" for i in range(1, 11)]},
                label="GET /products  不传参数，用默认值"),
            GET("/products?page=2&size=5", 200,
                {"page": 2, "size": 5, "items": [f"商品{i}" for i in range(6, 11)]}),
            GET("/products?page=3", 200, {"page": 3, "size": 10, "items": [f"商品{i}" for i in range(21, 26)]},
                label="GET /products?page=3  最后一页不满"),
            GET("/products?page=0", 422, loc=["query", "page"]),
            GET("/products?size=101", 422, loc=["query", "size"]),
        ],
    ),
    (
        "第 2 题  GET /orders  复用同一个分页依赖",
        [
            GET("/orders?size=12", 200, {"page": 1, "size": 12, "orders": [f"订单{i}" for i in range(1, 13)]}),
        ],
    ),
    (
        "第 3 题  GET /me、GET /settings  登录校验依赖",
        [
            GET("/me?token=secret123", 200, {"user": "alice"}),
            GET("/settings?token=secret123", 200, {"user": "alice", "theme": "dark"}),
            GET("/me", 401, {"detail": "无效的令牌"}, label="GET /me  不带 token"),
            GET("/me?token=wrong", 401, {"detail": "无效的令牌"}, label="GET /me?token=wrong  token 错误"),
            GET("/settings", 401, {"detail": "无效的令牌"}, label="GET /settings  不带 token"),
        ],
    ),
]

# 代码结构检查：(说明, 判断函数)。判断函数拿到 app.py 的源码，返回是否通过。
# 两个分页接口 + 至少一处登录校验，所以 Depends( 至少应该出现 3 次。
STRUCTURE = [
    ("用 Depends(...) 注入依赖，没有把参数重复写进每个路由",
     lambda source: source.count("Depends(") >= 3),
]


def error_locs(response):
    """取出 422 响应里所有报错的位置；取不到时返回 None。"""
    try:
        return [list(error["loc"]) for error in response.json()["detail"]]
    except (KeyError, TypeError, ValueError):
        return None


def diagnose(case, response):
    """状态码不符时，给出最可能的原因。"""
    expected, actual = case["status"], response.status_code
    if actual == 404:
        return "路由没匹配上：检查路径写法，花括号里的名字要和函数参数名一致。"
    if actual == 405:
        return "方法不对：检查用的是 @app.get 还是 @app.post。"
    if actual >= 500:
        return "服务端报错了：看终端里的 traceback。"
    if expected == 422:
        return "校验没生效：约束要写在依赖函数的参数上（Query 或类型注解）。"
    if expected == 401 and actual == 422:
        return "缺少 token 时应该返回 401，不是 422：把 token 设成可选（默认 None），再在依赖里判断并 raise HTTPException(401)。"
    if actual == 422:
        return "合法请求被拒绝了：检查类型和范围是不是写窄了、写反了，或者必填/可选搞错了。"
    if expected in (400, 401, 403, 404, 409) and actual in (200, 201):
        return "该报错的情况没有报错：检查判断条件，以及有没有 raise HTTPException。"
    if expected in (200, 201) and actual in (400, 401, 403, 404, 409):
        return "不该报错的情况报错了：检查判断条件是不是写反了。"
    return f"状态码不对：这一题要求返回 {expected}。"


def describe_json(expected, actual):
    """响应内容不一致时，尽量指出具体差在哪。"""
    if type(expected) is not type(actual):
        return f"类型不对：期望 {type(expected).__name__}，实际 {type(actual).__name__}。"
    if isinstance(expected, dict):
        missing = sorted(expected.keys() - actual.keys())
        extra = sorted(actual.keys() - expected.keys())
        if missing or extra:
            parts = []
            if missing:
                parts.append(f"缺少字段：{missing}")
            if extra:
                parts.append(f"多出了不该返回的字段：{extra}")
            return "；".join(parts)
        for key in expected:
            if expected[key] != actual[key]:
                return f"字段 {key} 不对。" + describe_json(expected[key], actual[key])
    if isinstance(expected, list):
        if len(expected) != len(actual):
            return f"数量不对：期望 {len(expected)} 个，实际 {len(actual)} 个。"
        for index, (want, got) in enumerate(zip(expected, actual), start=1):
            if want != got:
                return f"第 {index} 项不对。" + describe_json(want, got)
        return "检查列表顺序。"
    return f"值不对：期望 {expected!r}，实际 {actual!r}。"


def check_one(client, case):
    """返回问题列表；空列表表示这条用例通过。"""
    problems = []
    try:
        response = client.request(case["method"], case["path"], json=case["body"])
    except Exception:
        print("      服务端抛出了没有处理的异常，traceback：")
        traceback.print_exc(file=sys.stdout)
        return ["看上面 traceback 的最后几行定位到你的代码。"]

    if response.status_code != case["status"]:
        problems.append(f"期望 {case['status']}，实际 {response.status_code}")
        problems.append(diagnose(case, response))
        return problems

    if case["json"] is not None:
        actual_json = response.json()
        if actual_json != case["json"]:
            problems.append(f"期望响应 {case['json']}")
            problems.append(f"实际响应 {actual_json}")
            problems.append(describe_json(case["json"], actual_json))

    if case["loc"] is not None:
        found = error_locs(response)
        if found is None or case["loc"] not in found:
            problems.append(f"期望有一条报错指向 {case['loc']}，实际报错指向 {found or '没有报错信息'}")
            problems.append("这不是 FastAPI 自动校验的 422 格式，或者约束加到了别的字段上。")

    return problems


def main():
    failed = []
    total_failed = 0

    with TestClient(app) as client:
        for title, cases in TASKS:
            print(title)
            task_failed = 0
            for case in cases:
                problems = check_one(client, case)
                if not problems:
                    print(f"  ✓ {case['label']}")
                    continue
                task_failed += 1
                print(f"  ✗ {case['label']}")
                for line in problems:
                    print(f"      {line}")
            if task_failed:
                failed.append(title.split("  ")[0])
                total_failed += task_failed
            print()

    source = APP_FILE.read_text(encoding="utf-8")
    print("代码结构检查")
    for label, passed in STRUCTURE:
        if passed(source):
            print(f"  ✓ {label}")
        else:
            total_failed += 1
            failed.append(label)
            print(f"  ✗ {label}")
    print()

    if total_failed == 0:
        print("全部通过。接下来做 TASK.md 里「通过之后」的几件事。")
        return 0

    print(f"还差 {total_failed} 处，未通过：")
    for name in failed:
        print(f"  - {name}")
    print("只回看视频里对应的那一段，改完重新运行 python check.py。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
