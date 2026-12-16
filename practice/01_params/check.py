"""第一关评分脚本。

先在同目录的 app.py 里完成 TASK.md 的 5 道题，然后运行：python check.py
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


# 每条用例：(说明, 路径, 期望状态码, 期望响应 JSON, 期望的校验报错位置 loc)
# 期望响应为 None 表示不检查响应内容。
TASKS = [
    (
        "第 1 题  GET /products?min_price=  必填 float，≥ 0",
        [
            ("min_price=9.5", "/products?min_price=9.5", 200, {"min_price": 9.5}, None),
            ("min_price=0", "/products?min_price=0", 200, {"min_price": 0.0}, None),
            ("min_price=-0.01", "/products?min_price=-0.01", 422, None, ["query", "min_price"]),
            ("min_price=abc", "/products?min_price=abc", 422, None, ["query", "min_price"]),
            ("不传 min_price", "/products", 422, None, ["query", "min_price"]),
        ],
    ),
    (
        "第 2 题  GET /products/{product_id}  int，1–9999",
        [
            ("product_id=1", "/products/1", 200, {"product_id": 1}, None),
            ("product_id=9999", "/products/9999", 200, {"product_id": 9999}, None),
            ("product_id=0", "/products/0", 422, None, ["path", "product_id"]),
            ("product_id=10000", "/products/10000", 422, None, ["path", "product_id"]),
            ("product_id=abc", "/products/abc", 422, None, ["path", "product_id"]),
        ],
    ),
    (
        "第 3 题  GET /products/search/{keyword}  str，长度 1–20",
        [
            ("1 个字符", "/products/search/a", 200, {"keyword": "a"}, None),
            ("2 个中文字符", "/products/search/手机", 200, {"keyword": "手机"}, None),
            ("20 个字符", "/products/search/" + "x" * 20, 200, {"keyword": "x" * 20}, None),
            ("21 个字符", "/products/search/" + "x" * 21, 422, None, ["path", "keyword"]),
        ],
    ),
    (
        "第 4 题  GET /orders?limit=  可选 int，默认 10，1–100",
        [
            ("不传 limit", "/orders", 200, {"limit": 10}, None),
            ("limit=1", "/orders?limit=1", 200, {"limit": 1}, None),
            ("limit=100", "/orders?limit=100", 200, {"limit": 100}, None),
            ("limit=0", "/orders?limit=0", 422, None, ["query", "limit"]),
            ("limit=101", "/orders?limit=101", 422, None, ["query", "limit"]),
            ("limit=abc", "/orders?limit=abc", 422, None, ["query", "limit"]),
        ],
    ),
    (
        "第 5 题  GET /users/{user_id}/items?tag=  路径 int ≥ 1，查询 tag 可选",
        [
            ("不传 tag", "/users/1/items", 200, {"user_id": 1, "tag": None}, None),
            ("tag=hot", "/users/1/items?tag=hot", 200, {"user_id": 1, "tag": "hot"}, None),
            ("user_id=0", "/users/0/items", 422, None, ["path", "user_id"]),
            ("user_id=abc", "/users/abc/items", 422, None, ["path", "user_id"]),
        ],
    ),
]


def diagnose(expected_status, response):
    """状态码不符时，给出最可能的原因。"""
    actual = response.status_code
    if actual == 404:
        return "路由没匹配上：检查路径写法，花括号里的名字要和函数参数名一致。"
    if actual == 405:
        return "路径存在但方法不对：检查是不是用的 @app.get。"
    if actual >= 500:
        return "服务端报错了：看终端里的 traceback。"
    if expected_status == 422:
        return "校验没生效：约束要写在 Query(...) 或 Path(...) 里。"
    return "合法值被拒绝了：检查类型和范围是不是写窄了或写反了。"


def check_one(client, path, status, expected_json, loc):
    """返回问题列表；空列表表示这条用例通过。"""
    response = client.get(path)
    problems = []

    if response.status_code != status:
        problems.append(f"期望 {status}，实际 {response.status_code}")
        problems.append(diagnose(status, response))
        return problems

    if expected_json is not None and response.json() != expected_json:
        problems.append(f"期望响应 {expected_json}，实际 {response.json()}")
        problems.append("响应的 JSON 要和任务书完全一致：检查键名和值的类型。")

    if loc is not None:
        try:
            actual_loc = list(response.json()["detail"][0]["loc"])
        except (KeyError, IndexError, TypeError, ValueError):
            actual_loc = None
        if actual_loc != loc:
            problems.append(f"期望报错位置 {loc}，实际 {actual_loc}")
            problems.append("422 的响应体不是 FastAPI 默认的校验错误格式，或者约束加到了别的参数上。")

    return problems


def main():
    failed_tasks = []
    total_failed = 0

    with TestClient(app) as client:
        for title, cases in TASKS:
            print(title)
            task_failed = 0
            for label, path, status, expected_json, loc in cases:
                problems = check_one(client, path, status, expected_json, loc)
                if not problems:
                    print(f"  ✓ {label}")
                    continue
                task_failed += 1
                print(f"  ✗ {label}")
                for line in problems:
                    print(f"      {line}")
            if task_failed:
                failed_tasks.append(title.split("  ")[0])
                total_failed += task_failed
            print()

    if total_failed == 0:
        print("全部通过。接下来做 TASK.md 里「通过之后」的几件事。")
        return 0

    print(f"还差 {total_failed} 处，未通过：{'、'.join(failed_tasks)}。")
    print("只回看视频里对应的那一段，改完重新运行 python check.py。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
