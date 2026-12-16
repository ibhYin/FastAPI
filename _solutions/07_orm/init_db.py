"""第三步：建表 + 灌测试数据。

Base.metadata：所有继承 Base 的模型被登记在册，metadata 就是"图纸合集"。
create_all()：按图纸把还不存在的表建好；已存在的表不会动，重复跑也安全。
（真实项目里表结构变更用 Alembic 做迁移管理，学习阶段 create_all 够用。）

运行：python init_db.py
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import Base, Book

DATABASE_URL = "mysql+pymysql://root:fastapi-mysql123@127.0.0.1:3307/fastapi_test?charset=utf8mb4"
engine = create_engine(DATABASE_URL, echo=True)

# 现在 books 表会被建到 fastapi_test 库里（echo=True 会打印 CREATE TABLE 语句，可对照看）
Base.metadata.create_all(engine)

BOOKS = [
    Book(title="活着", author="余华", category="文学", price=28.00, stock=15),
    Book(title="三体", author="刘慈欣", category="科幻", price=45.00, stock=30),
    Book(title="白夜行", author="东野圭吾", category="悬疑", price=39.50, stock=20),
    Book(title="红楼梦", author="曹雪芹", category="古典", price=59.00, stock=10),
    Book(title="Python编程：从入门到实践", author="埃里克·马瑟斯", category="计算机", price=89.00, stock=12),
    Book(title="代码大全", author="史蒂夫·迈克康奈尔", category="计算机", price=99.00, stock=8),
    Book(title="三体Ⅱ·黑暗森林", author="刘慈欣", category="科幻", price=45.00, stock=18),
    Book(title="追风筝的人", author="卡勒德·胡赛尼", category="文学", price=36.00, stock=25),
]

with Session(engine) as session:
    if session.query(Book).count() > 0:
        print("books 表已有数据，跳过灌数")
    else:
        session.add_all(BOOKS)  # 把一批对象放进会话（相当于攒了一组 INSERT）
        session.commit()        # 提交事务，真正写进数据库
        print(f"已插入 {len(BOOKS)} 本测试图书")
