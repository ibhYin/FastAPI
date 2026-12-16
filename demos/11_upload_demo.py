"""第 11 篇：文件上传与下载——UploadFile 和 FileResponse。

依赖：pip install python-multipart（表单/文件上传必备）
运行：cd demos && uvicorn 11_upload_demo:app --port 3011
"""
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse

app = FastAPI(title="文件上传与下载")

UPLOAD_DIR = Path("uploaded")
UPLOAD_DIR.mkdir(exist_ok=True)


@app.post("/upload")
async def upload(file: UploadFile):
    """接收上传的文件，存到 uploaded/ 目录。"""
    # UploadFile 是 SpooledTemporaryFile：小文件在内存，大文件自动落盘，不占爆内存
    # content_type 是文件类型（image/png…）；filename 是原始文件名
    if file.content_type not in ("image/png", "image/jpeg", "text/plain"):
        raise HTTPException(status_code=415, detail="只支持 png/jpg/txt")

    # 文件名要清洗：不能让调用方用 ../ 把文件写到目录外（路径穿越攻击）
    safe_name = Path(file.filename).name
    dest = UPLOAD_DIR / safe_name
    contents = await file.read()
    if len(contents) > 1 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件不能超过 1MB")
    dest.write_bytes(contents)
    return {"saved_as": safe_name, "size": len(contents)}


@app.get("/files/{name}")
def download(name: str):
    """下载：FileResponse 自动带 Content-Disposition，浏览器触发下载。"""
    path = UPLOAD_DIR / Path(name).name
    if not path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, filename=path.name)
