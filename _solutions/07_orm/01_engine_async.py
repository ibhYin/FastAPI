"""ORM 第一步（异步版）：create_async_engine。

和同步版 01_engine.py 逐行对照，只改了三处：
1. 导入来源：sqlalchemy → sqlalchemy.ext.asyncio
2. 驱动：mysql+pymysql → mysql+aiomysql（环境里已装好 aiomysql）
3. 所有真正"连数据库"的调用都要加 await——发出 SQL 后挂起等回电，
   等待期间事件循环可以转去处理别的请求，这就是异步的价值。

面试常问点：async def 路由必须配异步引擎/AsyncSession；
如果在 async def 路由里用同步引擎，数据库一阻塞，整个事件循环都被卡住。
"""
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

# 门牌号里只有驱动名变了：pymysql → aiomysql，其余（地址、端口、库名、编码）完全一样
DATABASE_URL = "mysql+aiomysql://root:fastapi-mysql123@127.0.0.1:3307/fastapi_test?charset=utf8mb4"

engine = create_async_engine(
    DATABASE_URL,
    echo=True,           # 参数含义和同步版完全相同
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
    pool_pre_ping=True,
)


async def main():
    # async with：用完自动归还连接（和同步的 with 一个道理，只是全程异步）
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))  # 执行 SQL 也要 await
        print("连接成功，SELECT 1 =", result.scalar())

    # 程序收尾前显式释放：把池里所有连接都关掉。
    # 同步引擎进程退出会自动断，异步引擎的底层连接挂在事件循环上，
    # 不 dispose 的话退出时可能报 "Unclosed connection" 之类的警告
    await engine.dispose()


if __name__ == "__main__":
    # 异步程序的入口：asyncio.run() 负责启动事件循环、跑完 main、再关掉循环
    asyncio.run(main())
