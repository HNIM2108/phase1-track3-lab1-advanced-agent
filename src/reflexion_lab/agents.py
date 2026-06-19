from __future__ import annotations
from dataclasses import dataclass
from typing import Literal
from .mock_runtime import FAILURE_MODE_BY_QID, actor_answer, evaluator, reflector
from .schemas import AttemptTrace, QAExample, ReflectionEntry, RunRecord

@dataclass
class BaseAgent:
    agent_type: Literal["react", "reflexion"]
    max_attempts: int = 1
    def run(self, example: QAExample) -> RunRecord:
        reflection_memory: list[str] = []
        reflections: list[ReflectionEntry] = []
        traces: list[AttemptTrace] = []
        final_answer = ""
        final_score = 0
        for attempt_id in range(1, self.max_attempts + 1):
            answer = actor_answer(example, attempt_id, self.agent_type, reflection_memory)
            judge = evaluator(example, answer)
            # TODO: Replace with actual token count from LLM response
            token_estimate = 320 + (attempt_id * 65) + (120 if self.agent_type == "reflexion" else 0)
            # TODO: Replace with actual latency measurement
            latency_ms = 160 + (attempt_id * 40) + (90 if self.agent_type == "reflexion" else 0)
            trace = AttemptTrace(attempt_id=attempt_id, answer=answer, score=judge.score, reason=judge.reason, token_estimate=token_estimate, latency_ms=latency_ms)
            final_answer = answer
            final_score = judge.score
            if judge.score == 1:
                traces.append(trace)
                break
            
            # --- CODE HOÀN THIỆN TODO THỰC THI REFLEXION LOOP ---
            if self.agent_type == "reflexion" and attempt_id < self.max_attempts:
                # 1. Gọi hàm reflector để nhận bài học kinh nghiệm tự động
                reflection = reflector(example, attempt_id, judge)
                reflections.append(reflection)
                
                # 2. Gán thông tin phản tư vào trace hiện tại để theo dõi lịch sử
                trace.reflection = reflection
                
                # 3. Cập nhật ký ức phản tư để Actor sử dụng ở vòng lặp sau
                memory_entry = f"Lần thử {attempt_id} sai vì: {reflection.failure_reason}. Bài học: {reflection.lesson}. Chiến thuật mới: {reflection.next_strategy}"
                reflection_memory.append(memory_entry)
            traces.append(trace)
        total_tokens = sum(t.token_estimate for t in traces)
        total_latency = sum(t.latency_ms for t in traces)
        failure_mode = "none" if final_score == 1 else FAILURE_MODE_BY_QID.get(example.qid, "wrong_final_answer")
        return RunRecord(qid=example.qid, question=example.question, gold_answer=example.gold_answer, agent_type=self.agent_type, predicted_answer=final_answer, is_correct=bool(final_score), attempts=len(traces), token_estimate=total_tokens, latency_ms=total_latency, failure_mode=failure_mode, reflections=reflections, traces=traces)

class ReActAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(agent_type="react", max_attempts=1)

class ReflexionAgent(BaseAgent):
    def __init__(self, max_attempts: int = 3) -> None:
        super().__init__(agent_type="reflexion", max_attempts=max_attempts)
