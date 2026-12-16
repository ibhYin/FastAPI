"""第 3 关评分脚本。

先按 TASK.md 里的目录结构手写 app/ 下的代码，然后运行：python check.py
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

APP_DIR = Path(__file__).with_name("app")
MAIN_FILE = APP_DIR / "main.py"

if not MAIN_FILE.exists():
    print(f"没找到 {MAIN_FILE}。按 TASK.md 里的目录结构先手写 app/main.py，再运行本脚本。")
    sys.exit(2)

try:
    from app.main import app
except Exception:
    print("app/ 里的代码本身有错误，下面是 Python 的报错（看最后一行）：\n")
    traceback.print_exc(file=sys.stdout)
    sys.exit(2)


def GET(path, status, json=None, loc=None, label=None):
    return {"method": "GET", "path": path, "status": status,
            "json": json, "loc": loc, "label": label or f"GET {path}"}


# ---- 用例 -------------------------------------------------------------
# 用例按书写顺序执行。
#   GET(路径, 期望状态码, 期望响应 JSON, 报错位置)
# 期望响应为 None 表示不检查响应内容；报错位置为 None 表示不检查。
TASKS = [
    (
        "第 1 题  GET /users  用户列表",
        [
            GET("/users", 200, ["alice", "bob"]),
        ],
    ),
    (
        "第 2 题  GET /users/{name}  路径参数",
        [
            GET("/users/carol", 200, {"name": "carol"}),
        ],
    ),
    (
        "第 3 题  GET /items  商品列表",
        [
            GET("/items", 200, [{"id": 1, "name": "苹果"}, {"id": 2, "name": "香蕉"}]),
        ],
    ),
    (
        "第 4 题  GET /items/{item_id}  整数路径参数",
        [
            GET("/items/2", 200, {"id": 2, "name": "香蕉"}),
            GET("/items/9", 200, {"id": 9, "name": "未知商品"}),
            GET("/items/abc", 422, loc=["path", "item_id"]),
        ],
    ),
]

# 代码结构检查：(说明, 文件, 必须出现的字符串, 不允许出现的内容)
# 不允许出现的内容写成 (正则, 原因)。
STRUCTURE = [
    ("app/main.py 里用 include_router 组装路由", MAIN_FILE, ["include_router("], []),
    ("app/main.py 里没有直接写路由", MAIN_FILE, [],
     [(r"@app\.(get|post|put|patch|delete)\(", "路由要写到 routers/ 下的文件里，main.py 只负责组装。")]),
    ("app/routers/users.py 里用了 APIRouter", APP_DIR / "routers" / "users.py", ["APIRouter("], []),
    ("app/routers/items.py 里用了 APIRouter", APP_DIR / "routers" / "items.py", ["APIRouter("], []),
]

# 文档分组检查：(接口, 在 /docs 里应该归入的分组名)
TAGS = [
    ("/users", "users"),
    ("/users/{name}", "users"),
    ("/items", "items"),
    ("/items/{item_id}", "items"),
]


def error_locs(response):
    """取出 422 响应里所有报错的位置；取不到时返回 None。"""
    try:
        return [list(error["loc"]) for error in response.json()["detail"]]
    except (KeyError, TypeError, ValueError):
        return None


def diagnose(expected, response):
    """状态码不符时，给出最可能的原因。"""
    actual = response.status_code
    if actual == 404:
        return "路由没匹配上：检查路径写法（prefix + 路由路径），以及花括号里的名字要和参数名一致。"
    if actual == 405:
        return "方法不对：检查是不是用的 @router.get。"
    if actual >= 500:
        return "服务端报错了：看终端里的 traceback。"
    if expected == 422:
        return "校验没生效：路径参数要声明类型，例如 item_id: int。"
    return "合法请求被拒绝了：检查参数的类型声明。"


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
        response = client.get(case["path"])
    except Exception:
        print("      服务端抛出了没有处理的异常，traceback：")
        traceback.print_exc(file=sys.stdout)
        return ["看上面 traceback 的最后几行定位到你的代码。"]

    if response.status_code != case["status"]:
        problems.append(f"期望 {case['status']}，实际 {response.status_code}")
        problems.append(diagnose(case["status"], response))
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
            problems.append("检查约束是不是加到了别的参数上。")

    return problems


def structure_problem(path, required, forbidden):
    """通过返回 None，否则返回原因。"""
    if not path.exists():
        return "找不到这个文件。"
    source = path.read_text(encoding="utf-8")
    for part in required:
        if part not in source:
            return f"里面没有出现 {part}"
    for pattern, reason in forbidden:
        if re.search(pattern, source):
            return reason
    return None


def in_tag_group(client, path, tag):
    """检查 /docs 里这个接口是否归在 tag 这一组的下面。"""
    try:
        tags = client.get("/openapi.json").json()["paths"][path]["get"]["tags"]
    except (KeyError, TypeError):
        return False
    return tag in tags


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

        print("文档分组检查（对应 /docs 页面里的分组）")
        for path, tag in TAGS:
            label = f"{path} 归在 {tag} 组"
            if in_tag_group(client, path, tag):
                print(f"  ✓ {label}")
            else:
                total_failed += 1
                failed.append(label)
                print(f"  ✗ {label}")
                print(f'      在 APIRouter 上加 tags=["{tag}"]。')
        print()

    print("代码结构检查")
    for label, path, required, forbidden in STRUCTURE:
        problem = structure_problem(path, required, forbidden)
        if problem is None:
            print(f"  ✓ {label}")
        else:
            total_failed += 1
            failed.append(label)
            print(f"  ✗ {label}")
            print(f"      {problem}")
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
