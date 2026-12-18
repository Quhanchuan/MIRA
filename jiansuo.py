"""只编码查询，候选向量从本地库读取。"""
from build_database import DB, ROOT, load_database
from clip import CLIP


class Search:
    def __init__(self, folder=DB):
        self.folder = folder
        try:
            self.rows, self.images, self.texts = load_database(folder)
        except (OSError, ValueError, KeyError) as exc:
            raise RuntimeError("数据库缺失或损坏，请运行 python build_database.py") from exc
        self.by_id = {row["article_id"]: row for row in self.rows}
        if not (ROOT / "openclip.npz").is_file():
            raise RuntimeError("请把完整 openclip.npz 放到 clip.py 同级")
        self.model = CLIP()

    def text(self, text, top_k=5):
        if not text.strip():
            raise ValueError("文字不能为空")
        # N 张图对一段文字得到 [N,1]，取第 0 列。
        scores = self.model.similarity(self.images, self.model.encode_text(text))[:, 0]
        return self.format_results("text_to_image", scores, top_k)

    def image(self, path, top_k=5):
        # 一张图对 N 段文字得到 [1,N]，取第 0 行。
        scores = self.model.similarity(self.model.encode_image(path), self.texts)[0]
        return self.format_results("image_to_text", scores, top_k)

    def format_results(self, mode, scores, top_k):
        if type(top_k) is not int or top_k < 1:
            raise ValueError("top_k 必须为正整数")
        # 全量分数保持原行序，仅对返回的候选按分数排序。
        all_scores = [dict(article_id=row["article_id"], display_id=row["display_id"],
                           score=float(scores[i])) for i, row in enumerate(self.rows)]
        results = []
        for rank, i in enumerate(self.model.rank(scores)[:top_k], start=1):
            row = self.rows[i]
            results.append(dict(**all_scores[i], rank=rank, image_url="/images/" + row["article_id"],
                                headline=row["headline"], caption=row["caption"],
                                text=row["text"], source_url=row["url"]))
        return dict(mode=mode, total=len(scores), top_k=len(results),
                    results=results, all_scores=all_scores)
