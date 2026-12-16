# 14 后台任务 BackgroundTasks

> 代码来源：[demos/14_background_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/14_background_demo.py)

## 解决什么问题

注册后发欢迎邮件、下单后发短信、上传后生成缩略图——这些活**耗时但用户不用等结果**。同步执行的话，用户要干等 2 秒才收到响应。

`BackgroundTasks`：响应先回，任务在响应发送完之后执行。

## 原理

```mermaid
graph LR
    A["POST /register"] --> B["路由函数<br/>background_tasks.add_task(发邮件)"]
    B --> C["201 响应立刻返回"]
    C --> D["响应发送完毕"]
    D --> E["后台执行发邮件<br/>（同一进程，事件循环空隙跑）"]
```

注意边界：`BackgroundTasks` **跑在同一个进程里**，适合轻量异步收尾；重计算/大批量任务要用任务队列（Celery / RQ / ARQ）——这是面试的加分分界线。

## 代码逐段讲解

```python
def send_welcome_email(username: str):
    time.sleep(2)          # 模拟 SMTP 很慢
    ...                    # 真实场景：发邮件 / 写日志 / 推通知

@app.post("/register")
def register(username: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_welcome_email, username)   # 登记，不执行
    return {"registered": username, "note": "欢迎邮件正在发送，不用等它"}
```

- 参数 `background_tasks: BackgroundTasks` 由 FastAPI 注入。
- `add_task(函数, *参数)`：登记"响应之后跑什么"，立刻返回 201。
- 可以连续 `add_task` 多个任务，按登记顺序执行。

## 运行效果

```bash
cd demos && uvicorn 14_background_demo:app --port 3014

$ time curl -s -X POST "http://127.0.0.1:3014/register?username=alice"
{"registered":"alice","note":"欢迎邮件正在发送，不用等它"}
curl 实际耗时 ~0.03s        ← 没等那 2 秒

$ curl -s http://127.0.0.1:3014/log
{"log":"15:55:32 给 alice 发了欢迎邮件"}   ← 稍后查看：任务已完成
```

## 面试问答

**1. BackgroundTasks 和 Celery 怎么选？**

轻量收尾（发邮件、写审计日志）且单机部署 → BackgroundTasks，零基础设施。重计算、需要重试/调度/分布式 → Celery/ARQ + 消息队列（Redis）。判断标准：任务会不会丢、要不要重试、要不要跨机器。

**2. 后台任务抛异常了怎么办？**

异常会被 Starlette 捕获记录（默认不中断服务），但任务就丢了。要可靠：任务内部 try/except + 重试记录，或干脆交给 Celery（自带重试机制）。面试要点：**BackgroundTasks 没有持久化**，进程重启时未跑的任务直接消失。

**3. 后台任务会影响接口性能吗？**

任务在响应发送后才执行，不占响应时间；但它占着本进程的执行资源——CPU 密集任务会拖慢同进程其他请求。所以 CPU 密集走队列/独立进程，BackgroundTasks 只放轻 IO。
