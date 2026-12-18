"""按清单原顺序建库，验证通过后才替换旧库。"""
import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from clip import CLIP

ROOT = Path(__file__).resolve().parent
DB = ROOT / "database"
DEMO = ROOT.parent / "demo_data/cases.json"


def validate_row(row, seen):
    key = row["article_id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", key) or key in seen:
        raise ValueError(f"重复或非法 ID {key}")
    seen.add(key)
    for field in ("image", "caption", "headline", "text", "url"):
        if not isinstance(row.get(field), str) or not row[field].strip():
            raise ValueError(f"{key} 缺少有效字段 {field}")


def check_vector(v, key):
    if v.shape != (512,) or not np.isfinite(v).all() or not np.isclose(np.linalg.norm(v), 1, atol=1e-5):
        raise ValueError(f"{key} 特征维度、数值或长度异常")


def load_database(folder=DB):
    rows = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    if not rows:
        raise ValueError("数据库为空")
    features = []
    for kind in ("image", "text"):
        matrix = np.load(folder / f"{kind}_features.npy", allow_pickle=False)
        if matrix.shape != (len(rows), 512):
            raise ValueError(f"{kind} 矩阵形状异常 {matrix.shape}")
        features.append(matrix)
    seen = set()
    for i, row in enumerate(rows):
        validate_row(row, seen)
        key = row["article_id"]
        path = (folder / row["image"]).resolve()
        if path.parent != (folder / "images").resolve() or not path.is_file():
            raise ValueError(f"{key} 库内图片无效")
        if row["display_id"] != f"{i+1:02d}":
            raise ValueError(f"{key} 编号错位")
        for matrix in features:
            check_vector(matrix[i], key)
    return rows, *features


def build(manifest, folder):
    gallery = json.loads(manifest.read_text(encoding="utf-8-sig"))["gallery"]
    if not gallery:
        raise ValueError("清单为空")
    (folder / "images").mkdir(parents=True)
    rows, seen = [], set()
    for i, item in enumerate(gallery, start=1):
        key = item.get("article_id", f"第{i}条")
        try:
            validate_row(item, seen)
            source = (manifest.parent / item["image"]).resolve()
            source.relative_to(manifest.parent.resolve())
            with Image.open(source) as im:
                im.load()
                suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[im.format]
            row = {k: item[k] for k in ("article_id", "caption", "headline", "text", "url")}
            row.update(display_id=f"{i:02d}", image=f"images/{i:02d}{suffix}")
            shutil.copyfile(source, folder / row["image"])
            rows.append(row)
        except Exception as exc:
            raise ValueError(f"{key} 清单或图片错误: {exc}") from exc

    model = CLIP()
    images, texts = [], []
    # 两个矩阵的第 i 行都对应 rows[i]，可读编号从 01 开始。
    for row in rows:
        key = row["article_id"]
        try:
            image = model.encode_image(folder / row["image"])[0]
            text = model.encode_text(row["text"])[0]
            check_vector(image, key)
            check_vector(text, key)
            images.append(image)
            texts.append(text)
            print(row["display_id"], key)
        except Exception as exc:
            raise ValueError(f"{key} 编码失败: {exc}") from exc
    (folder / "metadata.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")
    for kind, values in (("image", images), ("text", texts)):
        np.save(folder / f"{kind}_features.npy", np.stack(values))
    saved, x, y = load_database(folder)
    assert saved == rows
    for i, row in enumerate(saved):
        for matrix, values in ((x, images), (y, texts)):
            np.testing.assert_array_equal(matrix[i], values[i], err_msg=row["article_id"])
    print("重载核对通过", x.shape, y.shape)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEMO)
    args = parser.parse_args()
    backup = ROOT / "database.previous"
    if backup.exists():
        raise RuntimeError("请先检查并移走 database.previous 备份")
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        stage = Path(temp) / "new"
        build(ROOT / args.manifest, stage)
        if DB.exists():
            DB.rename(backup)
        try:
            stage.rename(DB)
        except OSError:
            if backup.exists():
                backup.rename(DB)
            raise
        if backup.exists():
            shutil.rmtree(backup)


if __name__ == "__main__":
    main()
