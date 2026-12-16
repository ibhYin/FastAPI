# 11 文件上传与下载

> 代码来源：[demos/11_upload_demo.py](https://github.com/ibhYin/FastAPI/blob/main/demos/11_upload_demo.py)
> 前置依赖：`pip install python-multipart`（所有表单/文件上传的底层必需品）

## 解决什么问题

头像、附件、Excel 导入……凡是"客户端把文件发给服务器"都用文件上传。FastAPI 里一个 `UploadFile` 参数搞定，读取、大小、类型都能控制；下载用 `FileResponse` 一行。

## 原理与代码

```mermaid
graph LR
    A["multipart/form-data 请求"] --> B["UploadFile<br/>SpooledTemporaryFile"]
    B -- 小文件 --> C["内存"]
    B -- 大文件 --> D["临时文件落盘"]
    C --> E["await file.read()"]
    D --> E
    E --> F["写进服务器目录"]
```

`UploadFile` 不是把整个文件塞进内存：它是 **SpooledTemporaryFile**——小文件留内存，超过阈值自动落成临时文件，所以传大文件不会打爆内存。

```python
from fastapi import HTTPException, UploadFile
from pathlib import Path

@app.post("/upload")
async def upload(file: UploadFile):
    if file.content_type not in ("image/png", "image/jpeg", "text/plain"):
        raise HTTPException(status_code=415, detail="只支持 png/jpg/txt")

    safe_name = Path(file.filename).name          # 关键安全动作：去掉路径部分
    dest = UPLOAD_DIR / safe_name
    contents = await file.read()
    if len(contents) > 1 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件不能超过 1MB")
    dest.write_bytes(contents)
    return {"saved_as": safe_name, "size": len(contents)}
```

**三个安全点**：

1. `Path(file.filename).name`——只取文件名部分。客户端传 `../../etc/passwd` 这种名字时，不清洗就会**路径穿越**写到任意目录。
2. 校验 `content_type` 白名单——不要无差别接收任意文件。
3. 限制大小——`read()` 之后检查，或流式分块读。

下载一行：

```python
from fastapi.responses import FileResponse

@app.get("/files/{name}")
def download(name: str):
    path = UPLOAD_DIR / Path(name).name      # 同样要防路径穿越
    if not path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, filename=path.name)   # 自动带 Content-Disposition
```

## 运行效果

```bash
cd demos && uvicorn 11_upload_demo:app --port 3011
# 上传
$ curl -s -F "file=@./test.txt" http://127.0.0.1:3011/upload
{"saved_as":"test.txt","size":12}
# 下载
$ curl -s -O http://127.0.0.1:3011/files/test.txt
```

/docs 里的上传接口会出现文件选择框（这需要浏览器环境，自动化测试时用 TestClient 的文件模拟更方便：`client.post("/upload", files={"file": ("a.txt", b"内容")})`）。

## 面试问答

**1. `UploadFile` 和 `bytes = File()` 的区别？**

`bytes` 把整个文件读进内存，大文件会爆；`UploadFile` 是 SpooledTemporaryFile，大文件自动落盘，还带 filename/content_type 元数据。生产一律 `UploadFile`。

**2. 上传接口要防哪些安全问题？**

文件名路径穿越（清洗成纯文件名）、类型白名单（415）、大小限制（413）、存储目录与 Web 根隔离、下载时同样防穿越。若存对象存储（OSS/S3）则只存 key。

**3. 大文件上传怎么优化？**

分块读（`file.read(chunk)` 循环）写盘或直传对象存储；前端分片 + 断点续传；服务端避免全量读进内存。超大文件场景服务端只做"签名直传"，文件不过自己的服务器。
