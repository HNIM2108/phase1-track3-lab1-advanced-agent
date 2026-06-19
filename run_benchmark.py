from __future__ import annotations
import json
from pathlib import Path
import typer
from rich import print
from src.reflexion_lab.agents import ReActAgent, ReflexionAgent
from src.reflexion_lab.reporting import build_report, save_report
from src.reflexion_lab.utils import load_dataset, save_jsonl
app = typer.Typer(add_completion=False)

@app.command()
def main(dataset: str = "data/hotpot_mini.json", out_dir: str = "outputs/sample_run", reflexion_attempts: int = 3) -> None:
    examples = load_dataset(dataset)
    react = ReActAgent()
    reflexion = ReflexionAgent(max_attempts=reflexion_attempts)
    
    print(f"[bold yellow]🚀 BẮT ĐẦU CHẠY BENCHMARK VỚI {len(examples)} CÂU HỎI...[/bold yellow]")
    
    print("\n[bold blue]1. Đang chạy kiểm thử với ReAct Agent...[/bold blue]")
    react_records = []
    for idx, ex in enumerate(examples):
        print(f"   👉 [ReAct] Xử lý câu {idx+1}/{len(examples)} (QID: {ex.qid})")
        react_records.append(react.run(ex))
        
    print("\n[bold magenta]2. Đang chạy kiểm thử với Reflexion Agent...[/bold magenta]")
    reflexion_records = []
    for idx, ex in enumerate(examples):
        print(f"   🔄 [Reflexion] Xử lý câu {idx+1}/{len(examples)} (QID: {ex.qid})")
        reflexion_records.append(reflexion.run(ex))
        
    all_records = react_records + reflexion_records
    out_path = Path(out_dir)
    save_jsonl(out_path / "react_runs.jsonl", react_records)
    save_jsonl(out_path / "reflexion_runs.jsonl", reflexion_records)
    
    report = build_report(all_records, dataset_name=Path(dataset).name, mode="real_llm")
    json_path, md_path = save_report(report, out_path)
    print(f"\n[green]✅ Hoàn thành! Đã lưu kết quả vào:[/green] {json_path} và {md_path}")

if __name__ == "__main__":
    app()
