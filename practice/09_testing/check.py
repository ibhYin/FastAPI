"""第 9 关评分脚本。

你写的 test_app.py 要通过两轮考试：
  第 1 轮：对正确 app 跑——必须全绿；
  第 2 轮：对故意写坏的 app 跑——你的测试必须抓出错误（让 pytest 变红）。
运行：python check.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).parent

TEST_FILE = BASE_DIR / "test_app.py"
GOOD_APP = BASE_DIR / "app.py"

if not TEST_FILE.exists():
    print("没找到 test_app.py。按 TASK.md 手写测试，再运行本脚本。")
    sys.exit(2)

# 故意写坏的 app：三处 bug，对应 TASK.md 里 3、4、5、6 的关键状态码。
# 你的测试应当让它在 pytest 里至少红一个。
BROKEN_APP_SOURCE = GOOD_APP.read_text(encoding="utf-8")
BROKEN_APP_SOURCE = BROKEN_APP_SOURCE.replace(
    'raise HTTPException(status_code=404, detail="商品不存在")\n    return ITEMS[item_id]',
    'return {"detail": "商品不存在", "found": False}   # bug：不存在的商品不再返回 404',
)
BROKEN_APP_SOURCE = BROKEN_APP_SOURCE.replace(
    '@app.post("/items", status_code=201)',
    '@app.post("/items", status_code=200)   # bug：创建成功却返回 200',
)
BROKEN_APP_SOURCE = BROKEN_APP_SOURCE.replace(
    'price: float = Field(gt=0)',
    'price: float = Field(ge=0)   # bug：0 和负数价格不再被拒绝',
)
BROKEN_APP_SOURCE = BROKEN_APP_SOURCE.replace(
    '@app.delete("/items/{item_id}", status_code=204)',
    '@app.delete("/items/{item_id}", status_code=200)   # bug：删除返回 200 还带响应体',
).replace(
    "    del ITEMS[item_id]",
    "    return ITEMS.pop(item_id)   # bug：删除还把被删的商品返回了",
)


def run_pytest(app_source, label):
    """在临时目录里用指定版本的 app 跑学生的测试，返回 (通过?, 输出)。"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "app.py").write_text(app_source, encoding="utf-8")
        shutil.copy(TEST_FILE, tmp_path / "test_app.py")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "test_app.py", "-q", "--no-header", "-p", "no:cacheprovider"],
            cwd=tmp_path, capture_output=True, text=True, timeout=120,
            env=None,
        )
        output = (result.stdout + result.stderr)[-1800:]
        return result.returncode == 0, output


def main():
    source = TEST_FILE.read_text(encoding="utf-8")

    print("代码结构检查")
    structure_problems = []
    if "def test_" not in source:
        structure_problems.append("没有以 test_ 开头的测试函数：pytest 只收集 test_ 前缀的函数。")
    if "TestClient" not in source:
        structure_problems.append("没有用 TestClient：接口测试的标准做法是 TestClient(app)。")
    if structure_problems:
        total_failed = len(structure_problems)
        for line in structure_problems:
            print(f"  ✗ {line}")
        print("\n先补上基本结构再跑两轮考试。")
        return 1
    print("  ✓ test_ 函数 + TestClient 都在\n")

    print("第 1 轮  对正确的 app 跑你的测试（必须全绿）")
    ok_good, output_good = run_pytest(GOOD_APP.read_text(encoding="utf-8"), "good")
    if ok_good:
        print("  ✓ 全部通过")
    else:
        print("  ✗ 有测试在正确的 app 上挂了。pytest 输出（末尾）：")
        for line in output_good.splitlines()[-12:]:
            print(f"      {line}")
        return 1
    print()

    print("第 2 轮  对写坏的 app 跑你的测试（必须抓出 bug，pytest 要变红）")
    ok_broken, output_broken = run_pytest(BROKEN_APP_SOURCE, "broken")
    if not ok_broken:
        print("  ✓ 你的测试抓住了坏 app 的 bug")
        caught = sum(1 for line in output_broken.splitlines() if line.startswith("FAILED"))
        print(f"      共 {caught} 个测试报红（多抓不限，至少 1 个即合格）")
    else:
        print("  ✗ 坏 app 上你的测试居然全绿！")
        print("      说明关键行为没有被断言到。TASK.md 第 3、4、5、6 条的状态码")
        print("      （404 / 201 / 422 / 204）每一项都要 assert 具体值，不能只 assert 200。")
        return 1
    print()

    print("全部通过。接下来做 TASK.md 里「通过之后」的几件事。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
