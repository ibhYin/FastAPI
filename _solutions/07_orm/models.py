"""第二步：定义 ORM 模型——写 Python 类，让它映射成数据库的表。

ORM 的核心对照关系（背下来，面试必问）：
    Python 类     ↔  表        （Book 类 ↔ books 表）
    类的属性      ↔  表的列    （title 属性 ↔ title 列）
    类的一个实例  ↔  表里一行  （Book(title="活着") ↔ 一行记录）
"""
from datetime import datetime

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# Base：所有模型的"祖先类"。谁继承它，谁就被 SQLAlchemy 登记；
# 以后一句 create_all() 能把登记过的类一次性全部建成表
class Base(DeclarativeBase):
    pass


class Book(Base):
    # 表名。不写的话默认用类名小写（Book → book），团队习惯是显式写出来
    __tablename__ = "books"

    # 写法套路：属性名: Mapped[Python类型] = mapped_column(列的数据库特征)
    #
    # 主键：唯一标识一行。int 主键默认自增（autoincrement），
    # 对应 SQL：id INT NOT NULL AUTO_INCREMENT PRIMARY KEY
    id: Mapped[int] = mapped_column(primary_key=True)

    # String(100) ↔ VARCHAR(100)；nullable=False ↔ NOT NULL（书名必填）
    # index=True：给这列建索引，按书名查时不用全表扫描（面试常问）
    title: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    author: Mapped[str] = mapped_column(String(50), nullable=False)

    # str | None 类型注解 ↔ 可空列：允许 NULL，Python 里对应 None
    category: Mapped[str | None] = mapped_column(String(50))

    # 价格用 Numeric（定点数）不用 Float——浮点数算钱会丢精度（面试常问）
    price: Mapped[float] = mapped_column(Numeric(10, 2))

    # default=0：Python 侧给默认值（新建对象不传 stock 就自动是 0）
    stock: Mapped[int] = mapped_column(default=0)

    # server_default=func.now()：由数据库生成时间（执行 SQL 时的 NOW()），
    # 不依赖客户端机器的时钟
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
