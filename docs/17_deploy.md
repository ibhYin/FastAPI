# 17 部署：从 uvicorn 到生产

> 纯配置篇：没有新代码，讲"写好的项目怎么上线"。面试问"项目怎么部署的"就是这篇。

## 部署架构总览

```mermaid
graph LR
    U["用户"] --> N["Nginx :80/443<br/>反向代理 + 静态文件 + HTTPS"]
    N --> G1["uvicorn worker 1"]
    N --> G2["uvicorn worker 2"]
    N --> G3["uvicorn worker N"]
    G1 --> M[("MySQL")]
    G1 --> R[("Redis")]
```

三个角色：**Nginx** 挡在最前面（TLS、静态资源、负载均衡）；**uvicorn worker** 是真正跑 FastAPI 的进程；数据库在外。容器化后 Nginx 和 workers 各是一个容器。

## 第一层：开发期，uvicorn 单进程

```bash
uvicorn app.main:app --reload --port 8000
```

`--reload` 改代码自动重启，**只用于开发**——它是文件监视器，有性能开销且不安全。

## 第二层：单机生产，gunicorn 管 uvicorn workers

```bash
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

为什么要两层？uvicorn 是异步服务器但**单进程只吃一个 CPU 核**；gunicorn 是进程管理器，起 N 个 uvicorn worker 利用多核，worker 崩了自动拉起。

关键参数（面试爱问）：

| 参数 | 含义 | 经验值 |
|---|---|---|
| `-w` | worker 数 | `2 × CPU核数 + 1` |
| `-k` | worker 类型 | 必须 UvicornWorker 才支持 async |
| `--timeout` | 请求超时 | 默认 30s，长任务另算 |

## 第三层：容器化

```dockerfile
# Dockerfile（放在项目根目录）
FROM python:3.13-slim

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY app/ app/
COPY alembic/ alembic/
EXPOSE 8000

CMD ["gunicorn", "app.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

```yaml
# docker-compose.yml：应用 + 数据库一把起
services:
  web:
    build: .
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: mysql+pymysql://root:pass@db:3307/app   # 容器间用服务名 db
    depends_on:
      - db
  db:
    image: mysql:8.4
    environment:
      MYSQL_ROOT_PASSWORD: pass
    volumes: ["dbdata:/var/lib/mysql"]     # 数据卷：容器重建数据不丢
volumes:
  dbdata:
```

三个必答细节：配置全走环境变量（第 15 篇）；数据库数据挂 volumes；`depends_on` 不等数据库就绪，应用要有 `pool_pre_ping` + 重试。

## 第四层：Nginx 反向代理

```nginx
server {
    listen 80;
    server_name api.example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;     # 让 FastAPI 拿到真实客户端 IP
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /static/ {                              # 静态文件由 Nginx 直接服务
        alias /srv/static/;
    }
}
```

Nginx 的四件事：HTTPS 终结（证书挂这）、静态文件（不占 Python 进程）、负载均衡到多个 worker/机器、缓冲慢客户端（保护后端）。WebSocket 需要额外两行：`proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; Connection "upgrade";`（第 16 篇的连接才会被正确转发）。

## HTTPS

证书用 Let's Encrypt 免费签发（`certbot --nginx` 一条命令）；全站 HTTP 301 到 HTTPS；API 服务之间内网可走 HTTP，对外必须 TLS——登录密码在明文 HTTP 下就是裸奔。

## 面试问答

**1. 你的项目怎么部署的？**

标准叙述链：容器化（Dockerfile + compose）→ gunicorn 起 N 个 UvicornWorker 吃满多核 → Nginx 反代 + HTTPS + 静态文件 → 配置全走环境变量 → 数据库迁移上线前跑 `alembic upgrade head`。

**2. 为什么要 gunicorn + uvicorn 两层？**

gunicorn 管进程（多核、崩溃重启、优雅停机），uvicorn 管事件循环（跑 async app）。单 uvicorn 进程只利用一核；加一层进程管理器才吃得满服务器。

**3. 线上接口变慢，你的排查思路？**

① 看监控定位是哪类慢（网络/应用/数据库）；② 应用层：加耗时中间件（第 06 关的 X-Process-Time）分层计时；③ 数据库：慢查询日志、EXPLAIN、缺索引；④ 外部调用超时；⑤ 并发瓶颈：worker 数、连接池大小、事件循环被 CPU 密集代码阻塞。

**4. 零停机发布怎么做？**

多 worker/多实例滚动替换：新版本起好 → 健康检查通过 → Nginx 切流量 → 旧版本退出。前提：数据库迁移向后兼容（先加列后删列，分两次发布）。
