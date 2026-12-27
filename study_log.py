#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""StudyLog：一个零第三方依赖的命令行课程学习清单。"""

from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime
from pathlib import Path
import sys
from typing import Any


DEFAULT_DATA_FILE = Path(
    os.environ.get("STUDYLOG_FILE", Path(__file__).resolve().parent / "tasks.json")
)


def load_tasks(path: Path = DEFAULT_DATA_FILE) -> list[dict[str, Any]]:
    """读取任务列表；数据文件不存在时返回空列表。"""
    path = Path(path)
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取数据文件 {path}：{exc}") from exc
    if not isinstance(data, list):
        raise ValueError("数据文件格式错误：根节点应为列表。")
    return data


def save_tasks(tasks: list[dict[str, Any]], path: Path = DEFAULT_DATA_FILE) -> None:
    """以 UTF-8 编码保存任务；先写临时文件再替换，避免写入中断损坏数据。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with temp_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(tasks, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temp_path, path)
    except Exception:
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass
        raise


def validate_due(value: str | None) -> str | None:
    """校验 YYYY-MM-DD 日期，返回规范化后的字符串。"""
    if value is None or value == "":
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("截止日期格式应为 YYYY-MM-DD，例如 2026-12-30。") from exc
    return parsed.isoformat()


def add_task(
    tasks: list[dict[str, Any]], title: str, due: str | None = None
) -> dict[str, Any]:
    """添加任务并返回新任务。标题不能为空，日期必须合法。"""
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("任务标题不能为空。")
    task = {
        "id": max((int(item.get("id", 0)) for item in tasks), default=0) + 1,
        "title": clean_title,
        "due": validate_due(due),
        "done": False,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    tasks.append(task)
    return task


def find_task(tasks: list[dict[str, Any]], task_id: int) -> dict[str, Any]:
    """按编号查找任务；找不到时抛出带提示的 LookupError。"""
    for task in tasks:
        if int(task.get("id", -1)) == int(task_id):
            return task
    raise LookupError(f"未找到编号为 {task_id} 的任务。")


def set_done(tasks: list[dict[str, Any]], task_id: int, done: bool = True) -> dict[str, Any]:
    """设置任务完成状态并返回该任务。"""
    task = find_task(tasks, task_id)
    task["done"] = bool(done)
    return task


def remove_task(tasks: list[dict[str, Any]], task_id: int) -> dict[str, Any]:
    """删除任务并返回被删除的任务。"""
    task = find_task(tasks, task_id)
    tasks.remove(task)
    return task


def summarize(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """统计任务总数、完成数、待办数和完成率。"""
    total = len(tasks)
    done = sum(1 for task in tasks if task.get("done"))
    pending = total - done
    rate = round(done / total * 100, 1) if total else 0.0
    return {"total": total, "done": done, "pending": pending, "rate": rate}


def format_task(task: dict[str, Any], show_all: bool = True) -> str:
    """将任务格式化为适合终端阅读的一行。"""
    status = "✓" if task.get("done") else "○"
    due = task.get("due")
    due_text = "未设置截止日期"
    if due:
        due_text = f"截止 {due}"
        try:
            if not task.get("done") and date.fromisoformat(due) < date.today():
                due_text += "（已逾期）"
        except ValueError:
            pass
    line = f"[{status}] #{int(task['id']):<3} {task.get('title', '')}  |  {due_text}"
    return line


def print_tasks(tasks: list[dict[str, Any]], include_done: bool = True) -> None:
    """打印任务。没有任务可显示时给出提示。"""
    visible = tasks if include_done else [task for task in tasks if not task.get("done")]
    if not visible:
        print("目前没有符合条件的任务。" if include_done else "太棒了，目前没有待完成任务！")
        return
    for task in sorted(visible, key=lambda item: int(item.get("id", 0))):
        print(format_task(task))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="study_log.py",
        description="StudyLog：一个零第三方依赖的命令行课程学习清单。",
    )
    parser.add_argument(
        "--file",
        default=str(DEFAULT_DATA_FILE),
        help="数据文件路径（默认：项目目录下的 tasks.json）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="添加一条学习任务")
    add.add_argument("title", help="任务标题，需要用引号括起")
    add.add_argument("--due", help="截止日期，格式 YYYY-MM-DD")

    listing = sub.add_parser("list", help="查看任务")
    listing.add_argument("--pending", action="store_true", help="只显示未完成任务")

    done = sub.add_parser("done", help="将任务标记为已完成")
    done.add_argument("id", type=int, help="任务编号")

    reopen = sub.add_parser("reopen", help="将已完成任务重新标记为未完成")
    reopen.add_argument("id", type=int, help="任务编号")

    remove = sub.add_parser("remove", help="删除任务")
    remove.add_argument("id", type=int, help="任务编号")

    sub.add_parser("stats", help="查看完成情况统计")
    return parser


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    path = Path(args.file)
    try:
        tasks = load_tasks(path)
        if args.command == "add":
            task = add_task(tasks, args.title, args.due)
            save_tasks(tasks, path)
            print(f"已添加任务 #{task['id']}：{task['title']}")
        elif args.command == "list":
            print_tasks(tasks, include_done=not args.pending)
        elif args.command == "done":
            task = set_done(tasks, args.id, True)
            save_tasks(tasks, path)
            print(f"已完成任务 #{task['id']}：{task['title']}")
        elif args.command == "reopen":
            task = set_done(tasks, args.id, False)
            save_tasks(tasks, path)
            print(f"已重新打开任务 #{task['id']}：{task['title']}")
        elif args.command == "remove":
            task = remove_task(tasks, args.id)
            save_tasks(tasks, path)
            print(f"已删除任务 #{task['id']}：{task['title']}")
        elif args.command == "stats":
            summary = summarize(tasks)
            print(
                f"共 {summary['total']} 项任务：已完成 {summary['done']} 项，"
                f"待完成 {summary['pending']} 项，完成率 {summary['rate']}%。"
            )
    except (ValueError, LookupError, OSError) as exc:
        print(f"提示：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
