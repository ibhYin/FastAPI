"""第 14 篇：后台任务 BackgroundTasks——响应先回，杂活慢慢干。

运行：cd demos && uvicorn 14_background_demo:app --port 3014
"""
import time
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI

app = FastAPI(title="后台任务 BackgroundTasks")
LOG = Path(__file__).with_name("bg_log.txt")


def send_welcome_email(username: str):
    """模拟发邮件：耗 IO 但用户不需要等它的结果。"""
    time.sleep(2)  # 假装 SMTP 很慢
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} 给 {username} 发了欢迎邮件\n")


@app.post("/register")
def register(username: str, background_tasks: BackgroundTasks):
    """注册接口：立刻返回 201，发邮件这件事交给后台任务。

    BackgroundTasks 在响应发送完之后才执行任务——用户不等那 2 秒。
    """
    background_tasks.add_task(send_welcome_email, username)
    return {"registered": username, "note": "欢迎邮件正在发送，不用等它"}


@app.get("/log")
def read_log():
    """看后台任务干了什么。"""
    if not LOG.exists():
        return {"log": "（还没有记录）"}
    return {"log": LOG.read_text(encoding="utf-8")}
