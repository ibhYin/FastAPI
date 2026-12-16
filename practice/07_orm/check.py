"""第 7 关评分脚本。

前置：根目录 docker compose up -d 已执行，且你自己写的 init_db 已建好 books 表。
然后运行：python check.py
全部 ✓ 才算通过。每一行 ✗ 都会写明期望什么、实际得到什么，以及最可能的原因。
"""
import sys
import time
import traceback
import warnings
from pathlib import Path

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import pymysql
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

DB_ARGS = dict(host="127.0.0.1", port=3307, user="root", password="fastapi-mysql123",
               database="fastapi_test", charset="utf8mb4")
MARK = f"check{int(time.time())}"  # 本轮测试的标记，写进书名，方便定位和清理


def db_query(sql, args=None):
    """直连 MySQL 查询（绕开你的应用，验证数据真的落库了）。"""
    conn = pymysql.connect(**DB_ARGS)
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, args)
            return cursor.fetchall()
    finally:
        conn.close()


def db_cleanup():
    """清掉以前运行残留的标记书。"""
    try:
        conn = pymysql.connect(**DB_ARGS)
        try:
            with conn.cursor() as cursor:
                cursor.execute("DELETE FROM books WHERE title LIKE %s", (f"%{MARK[:9]}%",))
            conn.commit()
        finally:
            conn.close()
    except Exception:
        pass  # 表还不存在等情况，交给后面的用例去报具体错误


def db_ping():
    try:
        db_query("SELECT 1")
        return True
    except Exception:
        return False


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

    if not db_ping():
        print("连不上 MySQL（127.0.0.1:3307）。先在仓库根目录运行：docker compose up -d")
        return 1

    db_cleanup()
    client = TestClient(app)

    def request(method, path, **kwargs):
        try:
            return client.request(method, path, **kwargs)
        except Exception:
            print("服务端抛出了没有处理的异常，traceback：")
            traceback.print_exc(file=sys.stdout)
            return None

    # ---- 第 1 题：GET /books ------------------------------------------
    problems = []
    response = request("GET", "/books")
    if response is None:
        problems.append("看上面的 traceback。")
    elif response.status_code != 200:
        problems.append(f"GET /books 期望 200，实际 {response.status_code}")
    elif not isinstance(response.json(), list):
        problems.append(f"GET /books 应返回列表，实际 {type(response.json()).__name__}")
    else:
        items = response.json()
        if items:
            missing = {"id", "title", "author", "price", "stock"} - set(items[0].keys())
            if missing:
                problems.append(f"列表元素缺少字段：{sorted(missing)}（category 可为 null 但键要存在）")
    mark("第 1 题  GET /books  列表", problems)

    # ---- 第 2 题：POST 创建 ---------------------------------------------
    problems = []
    book_id = None
    payload = {
        "title": f"{MARK} 测试书",
        "author": f"{MARK}作者",
        "category": "测试",
        "price": 42.5,
    }
    response = request("POST", "/books", json=payload)
    if response is None:
        problems.append("POST 抛了异常，看上面的 traceback。")
    elif response.status_code != 201:
        problems.append(f"POST /books 期望 201，实际 {response.status_code}。"
                        "创建成功要用 status_code=201。")
    else:
        body = response.json()
        book_id = body.get("id")
        if not book_id:
            problems.append(f"POST 响应里没有 id：{body}")
        elif body.get("stock") != 0:
            problems.append(f"没传 stock 时应默认 0，实际 {body.get('stock')}。"
                            "检查 ORM 模型 mapped_column(default=0) 或请求模型默认值。")

        # 直连数据库验证：数据必须真的在 MySQL 里，不是内存 dict
        try:
            rows = db_query("SELECT title, author FROM books WHERE title LIKE %s", (f"%{MARK}%",))
            if not rows:
                problems.append("数据没出现在 MySQL 的 books 表里！你是用内存 list/dict 存的吗？"
                                "必须用 SQLAlchemy 写库（TASK.md 的硬要求）。")
        except Exception as exc:
            problems.append(f"直连数据库检查失败：{exc}")
    mark("第 2 题  POST /books  创建（含落库验证）", problems)

    if book_id is None:
        print("没有拿到 book_id，后面的用例无法执行。先修 POST。")
        return 1

    # ---- 第 3 题：查单条 + 404 --------------------------------------------
    problems = []
    response = request("GET", f"/books/{book_id}")
    if response is None or response.status_code != 200:
        problems.append(f"GET /books/{book_id} 期望 200，"
                        f"实际 {response.status_code if response else '异常'}")
    elif response.json().get("title") != payload["title"]:
        problems.append(f"查回来的书名不对：{response.json()}")

    response = request("GET", "/books/999999999")
    if response is None or response.status_code != 404:
        problems.append(f"查不存在的图书期望 404，实际 {response.status_code if response else '异常'}")
    elif response.json() != {"detail": "图书不存在"}:
        problems.append(f"404 的响应体应为 {{'detail': '图书不存在'}}，实际 {response.json()}")
    mark("第 3 题  GET /books/{id}  详情与 404", problems)

    # ---- 第 4 题：PUT 部分更新 ---------------------------------------------
    problems = []
    response = request("PUT", f"/books/{book_id}", json={"price": 50.0})
    if response is None or response.status_code != 200:
        problems.append(f"PUT 期望 200，实际 {response.status_code if response else '异常'}")
    else:
        body = response.json()
        if float(body.get("price", 0)) != 50.0:
            problems.append(f"PUT 后 price 应为 50.0，实际 {body.get('price')}")
        if body.get("title") != payload["title"]:
            problems.append(f"只传了 price，title 却变了：{body.get('title')}。"
                            "部分更新要用 model_dump(exclude_unset=True)，只改传了的字段。")

    rows = db_query("SELECT price FROM books WHERE id = %s", (book_id,))
    if not rows or float(rows[0][0]) != 50.0:
        problems.append("数据库里的 price 没变成 50.0：commit 了吗？")

    response = request("PUT", "/books/999999999", json={"price": 1})
    if response is None or response.status_code != 404:
        problems.append(f"更新不存在的图书期望 404，实际 {response.status_code if response else '异常'}")
    mark("第 4 题  PUT /books/{id}  部分更新", problems)

    # ---- 第 5 题：搜索 -----------------------------------------------------
    problems = []
    response = request("GET", f"/books/search?keyword={MARK[:12]}")
    if response is None or response.status_code != 200:
        problems.append(f"GET /books/search 期望 200，实际 {response.status_code if response else '异常'}")
    elif not any(item["id"] == book_id for item in response.json()):
        problems.append(f"按书名搜索（关键词 {MARK[:12]}）结果里没有刚创建的书：{response.json()}。"
                        "LIKE 的 % 要拼在参数值两侧。")

    response = request("GET", f"/books/search?keyword={MARK}作者")
    if response and response.status_code == 200:
        if not any(item["id"] == book_id for item in response.json()):
            problems.append("按作者搜索没匹配到：任务要求书名或作者都能命中（OR 条件）。")

    response = request("GET", "/books/search?keyword=不存在的关键词xyz")
    if response is not None and response.status_code == 200 and response.json() != []:
        problems.append(f"搜不到时应返回空列表 []，实际 {response.json()}")
    mark("第 5 题  GET /books/search  模糊搜索", problems)

    # ---- 第 6 题：DELETE ----------------------------------------------------
    problems = []
    response = request("DELETE", f"/books/{book_id}")
    if response is None or response.status_code != 204:
        problems.append(f"DELETE 期望 204，实际 {response.status_code if response else '异常'}。"
                        "删除成功用 status_code=204，并且不要 return 内容。")
    else:
        if response.content:
            problems.append(f"204 响应不应该有内容，实际 {response.content!r}")

    response = request("GET", f"/books/{book_id}")
    if response is None or response.status_code != 404:
        problems.append(f"删除后再查应 404，实际 {response.status_code if response else '异常'}")

    response = request("DELETE", f"/books/{book_id}")
    if response is None or response.status_code != 404:
        problems.append(f"重复删除应 404，实际 {response.status_code if response else '异常'}")
    mark("第 6 题  DELETE /books/{id}  删除与 204", problems)

    client.close()

    # ---- 代码结构检查 -------------------------------------------------------
    source = APP_FILE.read_text(encoding="utf-8")
    print("代码结构检查")
    structure_problems = []
    for token in ("create_engine", "sessionmaker", "Session", "Depends("):
        if token not in source:
            structure_problems.append(f"源码里没有 {token}：TASK.md 要求用 SQLAlchemy + Depends(get_db) 注入 Session。")
    if "get_db" not in source:
        structure_problems.append("没有 get_db 依赖：每个请求要一个独立 Session，请求结束关闭。")
    if structure_problems:
        total_failed += len(structure_problems)
        for line in structure_problems:
            print(f"  ✗ {line}")
    else:
        print("  ✓ SQLAlchemy + 依赖注入的代码结构都在")
    print()

    if total_failed == 0:
        print("全部通过。接下来做 TASK.md 里「通过之后」的几件事。")
        return 0

    print(f"还差 {total_failed} 处。只回看视频里对应的那一段，改完重新运行 python check.py。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
