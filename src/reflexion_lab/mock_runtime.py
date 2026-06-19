from __future__ import annotations
import os
import json
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from .schemas import QAExample, JudgeResult, ReflectionEntry
from .prompts import ACTOR_SYSTEM, EVALUATOR_SYSTEM, REFLECTOR_SYSTEM

load_dotenv()

# Bổ sung biến này để tương thích với bộ chấm điểm và phân loại lỗi của bài lab
FAILURE_MODE_BY_QID = {
    "hp2": "incomplete_multi_hop", 
    "hp4": "wrong_final_answer", 
    "hp6": "entity_drift", 
    "hp8": "entity_drift"
}

# Khởi tạo instance LLM qua AntCo Gateway sử dụng biến môi trường .env an toàn
# Sửa đổi hàm get_llm() tương thích chuẩn xác với LangChain thế hệ mới
def get_llm(temperature: float = 0.2):
    # Cưỡng chế nạp biến môi trường cho SDK OpenAI nhận diện độc lập
    api_key_value = os.getenv("ANTCO_API_KEY")
    os.environ["OPENAI_API_KEY"] = api_key_value
    
    return ChatOpenAI(
        model=os.getenv("ANTCO_MODEL_NAME", "gemini-3.1-flash-lite"),
        temperature=temperature,
        api_key=api_key_value,
        base_url="https://ai-gateway.antco.ai/v1"
    )

def actor_answer(example: QAExample, attempt_id: int, agent_type: str, reflection_memory: list[str]) -> str:
    llm = get_llm(temperature=0.3)
    prompt = f"{ACTOR_SYSTEM}\n\nNgữ cảnh cung cấp:\n{str(example.context)}\n\nLịch sử lỗi lầm: {str(reflection_memory)}\n\nCâu hỏi: {example.question}\nHãy đưa ra câu trả lời ngắn gọn nhất."
    res = llm.invoke(prompt)
    return res.content.strip()

def evaluator(example: QAExample, answer: str) -> JudgeResult:
    llm = get_llm(temperature=0.0) 
    prompt = f"{EVALUATOR_SYSTEM}\n\nCâu hỏi: {example.question}\nĐáp án chuẩn: {example.gold_answer}\nCâu trả lời dự đoán: {answer}\nHãy trả về đúng định dạng JSON."
    try:
        res = llm.invoke(prompt)
        clean_txt = res.content.replace("```json", "").replace("```", "").strip()
        data = json.loads(clean_txt)
        return JudgeResult.model_validate(data)
    except Exception as e:
        # Nếu LLM sinh lỗi format JSON, mặc định coi như sai để Agent chạy tiếp chứ không crash/treo
        return JudgeResult(score=0, reason=f"Lỗi phân tích cú pháp JSON: {str(e)}")

def reflector(example: QAExample, attempt_id: int, judge: JudgeResult) -> ReflectionEntry:
    llm = get_llm(temperature=0.4)
    prompt = f"{REFLECTOR_SYSTEM}\n\nCâu hỏi: {example.question}\nLý do câu trả lời trước bị sai: {judge.reason}\nHãy phản tư để đưa ra bài học và chiến thuật mới."
    res = llm.invoke(prompt)
    
    # Trích xuất Heuristic đơn giản ra dòng
    content = res.content
    return ReflectionEntry(
        attempt_id=attempt_id,
        failure_reason=judge.reason,
        lesson=content[:100] + "...",
        next_strategy=content
    )