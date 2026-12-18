"""在本地启动 uvicorn jiekou:app，通过 /docs 测试。"""
import tempfile
import logging
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from PIL import Image

from build_database import ROOT
from jiansuo import Search
from huatu import chart_png

UPLOADS = ROOT / "uploads"
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 20_000_000


@asynccontextmanager
async def lifespan(app):
    # 服务启动时只加载一次权重和已保存的候选向量。
    UPLOADS.mkdir(exist_ok=True)
    tempfile.tempdir = str(UPLOADS)
    app.state.search = Search()
    yield


app = FastAPI(title="图文双向检索", lifespan=lifespan)


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "templates/index.html")


def with_chart(data, include_chart, compact):
    # 只为网页请求绘图，沿用这一次检索的原序分数和排名。
    if include_chart:
        try:
            data["chart_png"] = chart_png(data["all_scores"], data["results"], compact)
        except Exception:
            logging.exception("匹配分数绘图失败")
            data["chart_png"] = None
    return data


class TextQuery(BaseModel):
    text: str = Field(max_length=2000)
    top_k: int = Field(default=5, strict=True, ge=1)


@app.get("/health")
def health(request: Request):
    search = request.app.state.search
    return {"ready": True, "total": len(search.rows), "dimension": search.images.shape[1]}


@app.post("/search/text")
def search_text(query: TextQuery, request: Request, include_chart: bool = False, compact: bool = False):
    if not query.text.strip():
        raise HTTPException(422, "text 不能为空或全为空白")
    return with_chart(request.app.state.search.text(query.text, query.top_k), include_chart, compact)


@app.post("/search/image")
def search_image(request: Request, file: UploadFile = File(...), top_k: int = Form(5, ge=1),
                 include_chart: bool = False, compact: bool = False):
    path = None
    try:
        # 不使用客户端文件名。写完关闭句柄，Windows 才能安全地重新打开。
        with tempfile.NamedTemporaryFile(dir=UPLOADS, delete=False) as temp:
            path = Path(temp.name)
            while chunk := file.file.read(65536):
                if temp.tell() + len(chunk) > MAX_BYTES:
                    raise HTTPException(413, "文件不能超过 10 MiB")
                temp.write(chunk)
        try:
            with Image.open(path, formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise HTTPException(413, "图片不能超过 2000 万像素")
                image.load()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            raise HTTPException(400, "请上传可解码的 JPEG、PNG 或 WebP 图片") from None
        return with_chart(request.app.state.search.image(path, top_k), include_chart, compact)
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


@app.get("/images/{article_id}")
def get_image(article_id: str, request: Request):
    search = request.app.state.search
    row = search.by_id.get(article_id)
    if row is None:
        raise HTTPException(404, "未找到该文章的图片")
    return FileResponse(search.folder / row["image"])
