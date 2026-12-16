"""第 4 关评分脚本。

先在同目录的 app.py 里完成 TASK.md 的题目，然后运行：python check.py
全部 ✓ 才算通过。每一行 ✗ 都会写明期望什么、实际得到什么，以及最可能的原因。
"""
import re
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


def POST(path, body, status, json=None, loc=None, label=None):
    return {"method": "POST", "path": path, "body": body, "status": status,
            "json": json, "loc": loc, "label": label or f"POST {path}  请求体={body}"}


# ---- 用例 -------------------------------------------------------------
# 用例按书写顺序执行。
#   GET(路径, 期望状态码, 期望响应 JSON, 报错位置)
#   POST(路径, 请求体, 期望状态码, 期望响应 JSON, 报错位置)
# 期望响应为 None 表示不检查响应内容；报错位置为 None 表示不检查。
TASKS = [
    (
        "第 1 题  GET /orders/{order_id}  查不到返回 404",
        [
            GET("/orders/1", 200, {"order_id": 1, "status": "待支付"}),
            GET("/orders/3", 200, {"order_id": 3, "status": "已完成"}),
            GET("/orders/99", 404, {"detail": "订单不存在"}),
            GET("/orders/abc", 422, loc=["path", "order_id"]),
        ],
    ),
    (
        "第 2 题  POST /withdraw  余额不足返回 400",
        [
            POST("/withdraw", {"amount": 30.5}, 200, {"balance_after": 69.5}),
            POST("/withdraw", {"amount": 100}, 200, {"balance_after": 0.0},
                 label="POST /withdraw  刚好取完"),
            POST("/withdraw", {"amount": 100.01}, 400, {"detail": "余额不足"}),
            POST("/withdraw", {"amount": 0}, 422, loc=["body", "amount"]),
        ],
    ),
    (
        "第 3 题  POST /users  用户名被占用返回 409",
        [
            POST("/users", {"username": "alice"}, 201, {"username": "alice"}),
            POST("/users", {"username": "admin"}, 409, {"detail": "用户名已存在"}),
            POST("/users", {"username": "ab"}, 422, loc=["body", "username"]),
        ],
    ),
    (
        "第 4 题  GET /coupons/{code}  自定义异常统一处理",
        [
            GET("/coupons/NEW5", 200, {"code": "NEW5", "discount": 5}),
            GET("/coupons/XXX", 400, {"detail": "优惠券不存在", "type": "business_error"}),
        ],
    ),
]

# 代码结构检查：(说明, 判断函数)。判断函数拿到 app.py 的源码，返回是否通过。
STRUCTURE = [
    ("定义了继承 Exception 的自定义异常类",
     lambda source: re.search(r"class\s+\w+\(Exception\)", source) is not None),
    ("用 @app.exception_handler(...) 注册了统一处理",
     lambda source: "@app.exception_handler(" in source),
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
        return "服务端报错了：看终端里的 traceback。是不是 raise 了异常但没有注册对应的 exception_handler？"
    if expected == 422:
        return "校验没生效：约束要写在 Pydantic 模型的 Field 或 Query/Path 里。"
    if actual == 422:
        return "合法请求被拒绝了：检查类型和范围是不是写窄了、写反了，或者必填/可选搞错了。"
    if expected == 201 and actual == 200:
        return "创建成功应该返回 201：在装饰器里加 status_code=201。"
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
        return ["看上面 traceback 的最后几行定位到你的代码。是不是 raise 了异常但没有注册对应的 exception_handler？"]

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
