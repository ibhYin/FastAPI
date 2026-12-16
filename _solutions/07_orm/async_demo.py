"""演示：await 暂停期间，事件循环真的在处理其他请求。

查询A、B 各"等数据库" 2 秒（用 sleep 假装，真实场景就是 await db.execute(...)）：
- 同步串行：A 等 2 秒 + B 等 2 秒 = 4 秒
- 异步：A 一发出查询就挂起，事件循环立刻去跑 B 和请求C，总耗时 ≈ 2 秒

运行：python async_demo.py
"""
import asyncio
import time


def now():
    return time.strftime("%H:%M:%S")


async def fake_query(name: str, seconds: int):
    print(f"{now()}  {name}: 发出查询 → await 处暂停")
    await asyncio.sleep(seconds)  # 纯等待，期间不占任何线程
    print(f"{now()}  {name}: 数据到了 → 从暂停处恢复")
    return f"{name}的结果"


async def other_request():
    # 模拟另一个请求：它在 A、B 都在等数据库的间隙里被处理完
    await asyncio.sleep(1)
    print(f"{now()}  请求C: 我趁 A、B 等数据库的空档跑完了（没人被我卡住）")


async def main():
    start = time.time()
    await asyncio.gather(
        fake_query("查询A", 2),
        fake_query("查询B", 2),
        other_request(),
    )
    print(f"总耗时 {time.time() - start:.1f} 秒 —— 同步写法这里得是 4+ 秒")


if __name__ == "__main__":
    asyncio.run(main())
