#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
# ============================================================
# AI 味检测器
# 作者：宋忠利 | 许可：禁止商用 | 版本：v1.0.0
# ============================================================
"""
AI 味检测器 v2.0 —— ai_flavor_check.py

功能：
  对中文文本做「AI 写作痕迹」检测，输出 0-100 的「AI 味指数」与命中的具体痕迹清单
  （14 项文本特征 + 句长均匀度 + 人称缺失 = 16 维）。
  - 支持单段文本 (--text)、文件 (--file)、批量目录 (--batch)、改写前后对比 (--compare)
  - 支持 JSON 输出 (--json)，便于上层 Skill / 平台解析
  - 纯标准库实现，零第三方依赖，可在任意 Python 3.8+ 环境运行
  - 规则文件 detection_rules.json 与本脚本同目录，可独立编辑

用法示例：
  # 1) 直接传一段文本
  python ai_flavor_check.py --text "今天给大家分享一个超级好用的好物，首先……"

  # 2) 检测一个 markdown / txt 文件
  python ai_flavor_check.py --file draft.md --platform xhs

  # 3) 改写前后对比（看 AI 味分数是否下降）
  python ai_flavor_check.py --compare before.txt after.txt

  # 4) 批量检测整个目录（递归找 .txt/.md）
  python ai_flavor_check.py --batch ./drafts/ --json

  # 5) 从 stdin 读入（管道）
  echo "今天分享一下..." | python ai_flavor_check.py

  # 6) 查看当前规则版本
  python ai_flavor_check.py --version

退出码：0 = 检测完成；1 = 输入错误（文件不存在等）。
"""

import argparse
import json
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# 规则文件与脚本同目录，便于整个 scripts/ 目录自包含、可搬迁
CONFIG_PATH = Path(__file__).resolve().parent / "detection_rules.json"


def load_rules() -> dict:
    if not CONFIG_PATH.exists():
        print(f"错误：规则文件未找到 — {CONFIG_PATH}", file=sys.stderr)
        sys.exit(1)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def split_sentences(text: str) -> list:
    """按中英文句号/问号/感叹号切句，保留标点。"""
    parts = re.split(r"(?<=[。！？!?])", text)
    return [p.strip() for p in parts if p and p.strip()]


def count_hits(text: str, patterns: list) -> tuple:
    """返回 (命中总次数, 首个命中示例片段)。"""
    total = 0
    example = None
    for pat in patterns:
        try:
            rx = re.compile(pat)
        except re.error:
            continue
        for m in rx.finditer(text):
            total += 1
            if example is None:
                start = max(0, m.start() - 6)
                end = min(len(text), m.end() + 6)
                example = text[start:end].replace("\n", " ")
    return total, example


def analyze(text: str, rules: dict = None) -> dict:
    """对一段文本做完整分析，返回结构化结果。"""
    if rules is None:
        rules = load_rules()
    dimensions_config = rules.get("dimensions", [])
    sentences = split_sentences(text)
    n_sent = max(1, len(sentences))
    n_chars = len(re.sub(r"\s", "", text))

    detail = []
    weighted_sum = 0.0
    weight_total = 0.0

    for dim in dimensions_config:
        key = dim["key"]
        weight = dim["weight"]
        threshold = dim["threshold"]
        patterns = dim.get("patterns", [])
        count, example = count_hits(text, patterns)
        density = count / n_sent
        signal = min(1.0, density / threshold) if threshold > 0 else (1.0 if count > 0 else 0.0)
        pts = weight * signal
        weighted_sum += pts
        weight_total += weight
        if count > 0:
            detail.append({
                "dimension": key,
                "name": dim.get("name", key),
                "hits": count,
                "example": example,
                "points": round(pts, 1),
            })

    # 句长均匀度维度
    lengths = [len(re.sub(r"\s", "", s)) for s in sentences if len(s.strip()) > 0]
    if lengths:
        mean_len = sum(lengths) / len(lengths)
        if mean_len > 0:
            var = sum((x - mean_len) ** 2 for x in lengths) / len(lengths)
            cv = (var ** 0.5) / mean_len
        else:
            cv = 0.0
    else:
        cv = 0.0
    uniform_full = rules.get("uniform_cv_full", 0.30)
    uniform_signal = max(0.0, min(1.0, (uniform_full - cv) / uniform_full)) if uniform_full > 0 else 0.0
    uniform_pts = rules.get("uniform_weight", 8) * uniform_signal
    weighted_sum += uniform_pts
    weight_total += rules.get("uniform_weight", 8)
    if uniform_signal > 0.05:
        detail.append({
            "dimension": "sentence_uniformity",
            "name": "句长均匀度",
            "hits": round(cv, 3),
            "example": f"句长方差系数 CV={cv:.2f}（越低越像 AI 的机械均匀）",
            "points": round(uniform_pts, 1),
        })

    # 人称缺失维度
    person_pronouns = rules.get("person_pronouns", ["我", "我们", "你", "你们"])
    person_hits = sum(text.count(p) for p in person_pronouns)
    person_signal = 0.0 if person_hits > 0 else 1.0
    person_pts = rules.get("person_weight", 6) * person_signal
    weighted_sum += person_pts
    weight_total += rules.get("person_weight", 6)
    if person_signal > 0:
        detail.append({
            "dimension": "no_personal_voice",
            "name": "人称缺失（无人味）",
            "hits": 0,
            "example": "全文未见「我/你/我们」等人称，缺少人的声音",
            "points": round(person_pts, 1),
        })

    index = round(100.0 * weighted_sum / weight_total) if weight_total > 0 else 0
    index = max(0, min(100, index))

    dims_hit = len([d for d in detail if d["dimension"] not in ("sentence_uniformity", "no_personal_voice")])
    conf = "high" if dims_hit >= 4 else ("medium" if dims_hit >= 2 else "low")

    if index >= 70:
        level = "重度 AI 味"
    elif index >= 45:
        level = "明显 AI 味"
    elif index >= 25:
        level = "轻微 AI 味"
    else:
        level = "接近真人"

    return {
        "ai_index": index,
        "level": level,
        "char_count": n_chars,
        "sentence_count": n_sent,
        "personal_voice": person_hits > 0,
        "confidence": conf,
        "rules_version": rules.get("version", "unknown"),
        "details": sorted(detail, key=lambda d: d["points"], reverse=True),
    }


def render_human(result: dict, label: str = "") -> str:
    head = f"【{label}】" if label else ""
    lines = []
    lines.append(f"{head}AI 味指数：{result['ai_index']}/100  （{result['level']}）")
    lines.append(f"字数：{result['char_count']}  句子数：{result['sentence_count']}  "
                 f"人称声音：{'有' if result['personal_voice'] else '无'}")
    if result["details"]:
        lines.append("命中痕迹：")
        for d in result["details"]:
            ex = d.get("example") or ""
            lines.append(f"  · {d.get('name', d['dimension'])}（{d['hits']} 处 / 扣 {d['points']} 分）：{ex}")
    else:
        lines.append("未检出明显 AI 痕迹。")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(
        description="AI 味检测器：输出 0-100 分 AI 味指数 + 16 维痕迹清单",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：python ai_flavor_check.py --file draft.md --platform xhs",
    )
    ap.add_argument("--text", help="直接传入待检测文本")
    ap.add_argument("--file", help="待检测文本文件路径（.txt/.md）")
    ap.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"),
                    help="改写前后对比：传入 before.txt after.txt")
    ap.add_argument("--version", action="store_true", help="显示规则版本")
    ap.add_argument("--batch", help="批量检测目录（递归查找 .txt/.md）")
    ap.add_argument("--platform", choices=["xhs", "gzh", "dy", "general"],
                    help="目标平台（仅用于报告标注）")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = ap.parse_args()

    if args.version:
        rules = load_rules()
        print(json.dumps({
            "rules_version": rules.get("version", "unknown"),
            "total_dimensions": len(rules.get("dimensions", [])),
            "dimensions": [d["key"] for d in rules.get("dimensions", [])],
            "config_path": str(CONFIG_PATH),
        }, ensure_ascii=False, indent=2))
        return

    if args.batch:
        bp = Path(args.batch)
        if not bp.exists() or not bp.is_dir():
            print(f"错误：目录未找到 — {args.batch}", file=sys.stderr)
            sys.exit(1)
        results = []
        txt_files = [p for p in bp.rglob("*") if p.suffix.lower() in (".txt", ".md")]
        if not txt_files:
            print(f"提示：目录 {args.batch} 下未找到 .txt 或 .md 文件", file=sys.stderr)
        for p in sorted(txt_files):
            txt = p.read_text(encoding="utf-8", errors="ignore")
            r = analyze(txt)
            r["file"] = str(p)
            results.append(r)
        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))
        else:
            for r in results:
                print(render_human(r, label=Path(r["file"]).name))
                print("-" * 40)
        return

    if args.compare:
        before_p = Path(args.compare[0])
        after_p = Path(args.compare[1])
        if not before_p.exists():
            print(f"错误：改写前文件未找到 — {args.compare[0]}", file=sys.stderr)
            sys.exit(1)
        if not after_p.exists():
            print(f"错误：改写后文件未找到 — {args.compare[1]}", file=sys.stderr)
            sys.exit(1)
        before_txt = before_p.read_text(encoding="utf-8", errors="ignore")
        after_txt = after_p.read_text(encoding="utf-8", errors="ignore")
        rb = analyze(before_txt)
        ra = analyze(after_txt)
        delta = rb["ai_index"] - ra["ai_index"]
        if args.json:
            print(json.dumps({"before": rb, "after": ra, "delta": delta, "improved": delta > 0},
                             ensure_ascii=False, indent=2))
        else:
            print(render_human(rb, label="改写前"))
            print()
            print(render_human(ra, label="改写后"))
            print()
            print(f"AI 味指数变化：{rb['ai_index']} → {ra['ai_index']}  "
                  f"（下降 {delta} 分，{'有效' if delta > 0 else '未改善'}）")
        return

    if args.file:
        fp = Path(args.file)
        if not fp.exists():
            print(f"错误：文件未找到 — {args.file}", file=sys.stderr)
            sys.exit(1)
        text = fp.read_text(encoding="utf-8", errors="ignore")
    elif args.text:
        text = args.text
    else:
        if not sys.stdin.isatty():
            text = sys.stdin.read()
        else:
            print("用法：python ai_flavor_check.py --text \"待检测文本\"", file=sys.stderr)
            print("       python ai_flavor_check.py --file input.txt", file=sys.stderr)
            print("       python ai_flavor_check.py --compare before.txt after.txt", file=sys.stderr)
            print("       python ai_flavor_check.py --batch ./目录", file=sys.stderr)
            sys.exit(1)

    result = analyze(text)
    if args.platform:
        result["platform"] = args.platform
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_human(result))


if __name__ == "__main__":
    main()
