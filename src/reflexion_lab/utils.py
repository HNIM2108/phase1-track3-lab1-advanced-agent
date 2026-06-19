from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Iterable
from .schemas import QAExample, RunRecord

def normalize_answer(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text

def load_dataset(path: str | Path) -> list[QAExample]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    
    # Kiểm tra nếu đây là file mẫu hotpot_mini.json (đã chuẩn format) thì xử lý bình thường
    if isinstance(raw, list) and len(raw) > 0 and "qid" in raw[0]:
        return [QAExample.model_validate(item) for item in raw]
        
    # NẾU ĐÂY LÀ FILE ĐỢT REPO LỚN (HotpotQA gốc), tự động map lại cấu trúc
    processed_examples = []
    for item in raw:
        # 1. Trích xuất text từ mảng list lồng nhau của trường context gốc
        context_list = []
        for ctx in item.get("context", []):
            if isinstance(ctx, list) and len(ctx) >= 2:
                title = ctx[0]
                # Ghép mảng các câu text lại thành một đoạn văn duy nhất
                text_sentences = ctx[1]
                text_content = " ".join(text_sentences) if isinstance(text_sentences, list) else str(text_sentences)
                context_list.append({"title": title, "text": text_content})
            elif isinstance(ctx, dict):
                context_list.append(ctx)

        # 2. Tạo dictionary trung gian bọc đúng tên trường quy định của lab
        mapped_item = {
            "qid": item.get("qid") or item.get("_id") or "unknown_qid",
            "difficulty": item.get("difficulty") or item.get("level") or "medium",
            "question": item.get("question", ""),
            "gold_answer": item.get("gold_answer") or item.get("answer") or "unknown_answer",
            "context": context_list
        }
        
        # Đẩy dữ liệu đã làm sạch vào danh sách xác thực Pydantic
        processed_examples.append(QAExample.model_validate(mapped_item))
        
    return processed_examples[:100]

def save_jsonl(path: str | Path, records: Iterable[RunRecord]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(record.model_dump_json() + "\n")
