"""ORM 第一步：创建引擎（Engine）。

先搞清两个词：
- ORM：Object Relational Mapping（对象关系映射），就是让"Python 类/对象"
  和"数据库的表/行"自动对应起来。以后操作数据库像操作 Python 对象，
  不用一句一句手写 SQL——它是个"翻译官"，把对象操作翻译成 SQL。
- Engine（引擎）：SQLAlchemy 的大管家。它自己不干活，
  真正连数据库的是它手里的"连接池"（pool）。

面试要点：create_engine() 只是"注册门牌号"，并不会立刻连上数据库；
真正发第一条 SQL 时，才从连接池里拿一条连接。这叫"懒加载/延迟连接"。
"""
from sqlalchemy import create_engine, text

# 连接串（URL）逐段拆解，格式：方言+驱动://用户名:密码@主机:端口/数据库名?charset=编码
#
#   mysql          —— 目标数据库是 MySQL（"方言"）
#   +pymysql       —— 用 pymysql 这个驱动去连（相当于寄快递选的快递公司）
#   root           —— 用户名
#   fastapi-mysql123 —— 密码（来自 docker-compose.yml 的 MYSQL_ROOT_PASSWORD）
#   127.0.0.1:3307 —— 地址和端口。注意！容器里的 MySQL 是 3306，
#                     docker-compose 把它映射到了宿主机的 3307，所以要写 3307
#   /fastapi_test  —— 要连的数据库（docker 里已建好）
#   charset=utf8mb4 —— 连接编码，支持中文和 emoji，防止存中文变乱码
DATABASE_URL = "mysql+pymysql://root:fastapi-mysql123@127.0.0.1:3307/fastapi_test?charset=utf8mb4"

engine = create_engine(
    DATABASE_URL,
    echo=True,           # 回显：把 ORM/引擎实际执行的 SQL 打印到终端，学习阶段必备
    pool_size=5,         # 连接池常备 5 条连接（类比：总机常备 5 条电话线）
    max_overflow=10,     # 高峰期最多再临时多开 10 条，用完归还
    pool_recycle=3600,   # 一条连接用满 1 小时强制换新
                         # （防止 MySQL 服务端把闲置太久的连接掐断，
                         #   否则会报 "MySQL server has gone away"）
    pool_pre_ping=True,  # 每次从池里取连接前先" ping "一下，断了自动换新
)

# 引擎全局建一个就够（它线程安全，内部自动管理连接池），
# 不要每个请求都 create_engine()，那等于每次都新开一家总机。
if __name__ == "__main__":
    # with 语法保证：用完自动把连接"还"回池子，而不是关掉，下次还能复用
    with engine.connect() as conn:
        # 2.0 版本开始，写原生 SQL 字符串必须用 text() 包一层
        result = conn.execute(text("SELECT 1"))
        # scalar()：取结果的第一行第一列，这里就是数字 1
        print("连接成功，SELECT 1 =", result.scalar())
