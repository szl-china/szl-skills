# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
"""对标账号「结构公式」库（szl-social-content-studio 技能 · 方向3）

抽取颗粒度（用户 2026-10-08 定）：**只抽结构公式**。

允许入库：这段内容是怎么搭起来的 —— 开头承担什么功能、中间怎么推进、证据怎么摆、结尾留什么钩子。
禁止入库：对方的原句、标题原文、具体选题、图片、数据。
判据：拿走这条之后你能写出**自己的**内容，而不是复述对方那篇。library 里 INT- 开头的是技能内部沉淀，
外部对标账号抽出来的以 SF- 开头，两者混用时优先 SF-。

用法：
  python scripts/benchmark.py list  [--platform xhs] [--vertical food]
  python scripts/benchmark.py use   --platform xhs [--vertical food]   写稿前取可用结构
  python scripts/benchmark.py show  --id INT-xhs-001
  python scripts/benchmark.py template                                 打印空模板
  python scripts/benchmark.py add   --platform xhs --vertical food --account "某账号" \
                                    --homepage "https://..." --name "痛点前置型" \
                                    --pattern "痛点场景开头 → 3 步拆解 → 对比数据 → 提问钩子" \
                                    --source "用户提供主页链接，写技能的人核对" --samples 12 \
                                    [--scenes 探店] [--validation-rule "必须 3 步以上"] [--note ""]
  python scripts/benchmark.py verify                                   完整性 + 反抄袭红线校验
"""
import argparse
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIB = os.path.join(ROOT, "benchmarks", "structure-formulas.json")
PLATFORMS = ["all", "xhs", "douyin", "moments", "zhihu"]
CN = {"all": "全平台", "xhs": "小红书", "douyin": "抖音/视频号", "moments": "朋友圈/微博", "zhihu": "知乎"}
# 反抄袭红线：出现这些词说明抽的是内容不是结构
FORBIDDEN = ["原文", "原句", "摘录", "标题原文", "全文照搬", "台词"]


def load():
    if not os.path.isfile(LIB):
        print("[参数/输入错误] 结构公式库不存在：%s" % LIB)
        sys.exit(2)
    with io.open(LIB, encoding="utf-8") as f:
        return json.load(f)


def save(lib):
    tmp = LIB + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(lib, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LIB)


def match(f, platform, vertical):
    plats = f.get("for_platform") or []
    if platform and platform not in plats and "all" not in plats:
        return False
    if vertical:
        vs = f.get("for_vertical") or []
        if vs and vertical not in vs:
            return False
    return True


def hit_bad(text):
    return sorted({w for w in FORBIDDEN if w in text})


def cmd_template(args):
    print(json.dumps({
        "id": "SF-<平台>-<序号>",
        "name": "结构名，如 痛点前置型 / 结论前置型 / 清单递进型",
        "for_platform": ["xhs | douyin | moments | zhihu"],
        "for_format": ["图文 | 短视频 | 短文案"],
        "for_vertical": ["pet | food | beauty | parenting | fashion-women | health-pharmacy"],
        "scenes": ["适合什么场景"],
        "pattern": "这一步干什么 → 下一步干什么 → 结尾留什么钩子",
        "validation_rule": "套这条结构时必须满足的硬条件",
        "source": "来源（必填）：谁提供的主页链接、谁核对的",
        "samples": 0,
        "note": "",
    }, ensure_ascii=False, indent=2))
    print("\npattern 写的是「这一块干什么」，不是「这一块写了什么」。")


def cmd_list(args):
    lib = load()
    rows = [f for f in lib.get("formulas", []) if match(f, args.platform, args.vertical)]
    if not rows:
        print("没有符合条件的结构公式。用 template 看格式，用 add 入库。")
        return 0
    ext = [f for f in rows if f.get("id", "").startswith("SF-")]
    print("共 %d 条（外部对标 %d 条 / 内部沉淀 %d 条）" % (len(rows), len(ext), len(rows) - len(ext)))
    print("-" * 78)
    for f in rows:
        print("[%s] %s" % (f.get("id"), f.get("name")))
        print("   平台 %s | 垂类 %s | 形态 %s" % (
            "/".join(CN.get(p, p) for p in (f.get("for_platform") or [])),
            "/".join(f.get("for_vertical") or []) or "通用",
            "/".join(f.get("for_format") or []) or "-"))
        print("   %s" % f.get("pattern"))
    return 0


def cmd_use(args):
    lib = load()
    rows = [f for f in lib.get("formulas", []) if match(f, args.platform, args.vertical)]
    if not rows:
        print("%s / %s 没有可用结构公式，改用通用写法：references/writing-engine.md"
              % (CN.get(args.platform), args.vertical or "通用"))
        return 0
    ext = [f for f in rows if f.get("id", "").startswith("SF-")]
    print("可用于 %s / %s 的结构公式 %d 条（外部对标 %d）"
          % (CN.get(args.platform), args.vertical or "通用", len(rows), len(ext)))
    print("=" * 78)
    for f in rows:
        print("[%s] %s%s" % (f.get("id"), f.get("name"),
                             "  ← 外部对标" if f.get("id", "").startswith("SF-") else ""))
        print("   结构：%s" % f.get("pattern"))
        if f.get("validation_rule"):
            print("   硬条件：%s" % f["validation_rule"])
        if f.get("scenes"):
            print("   适合：%s" % "、".join(f["scenes"]))
        print("   来源：%s（样本 %s 篇）" % (f.get("source"), f.get("samples", "未标注")))
        print()
    print("=" * 78)
    print("红线：只套结构，不抄文案、不抄选题、不搬图；套完必须用自己的真实素材填内容。")
    return 0


def cmd_show(args):
    lib = load()
    for f in lib.get("formulas", []):
        if f.get("id") == args.id:
            print(json.dumps(f, ensure_ascii=False, indent=2))
            return 0
    print("[参数/输入错误] 没有 id=%s 的公式" % args.id)
    return 2


def cmd_add(args):
    lib = load()
    if args.platform not in PLATFORMS:
        print("[参数/输入错误] --platform 只能是 %s" % "/".join(PLATFORMS))
        return 2
    if args.samples < 1:
        print("[参数/输入错误] --samples 必须 ≥1（这条结构是从几篇作品归纳出来的？写 0 等于没依据）")
        return 2
    if not args.source.strip():
        print("[参数/输入错误] --source 出处不能为空（写清链接来源 + 谁核对的）")
        return 2
    bad = hit_bad(args.pattern + " " + args.name)
    if bad:
        print("[红线拦截] 抽的是内容不是结构，命中：%s" % "、".join(bad))
        print("pattern 只写「这一块干什么」，不要写对方原句 / 原文 / 摘录。")
        return 2

    rows = lib.get("formulas", [])
    n = len([f for f in rows if f.get("id", "").startswith("SF-%s-" % args.platform)]) + 1
    fid = "SF-%s-%03d" % (args.platform, n)
    while any(f.get("id") == fid for f in rows):
        n += 1
        fid = "SF-%s-%03d" % (args.platform, n)

    rows.append({
        "id": fid,
        "name": args.name.strip(),
        "account": args.account.strip(),
        "homepage": args.homepage.strip(),
        "for_platform": [args.platform],
        "for_format": [args.format] if args.format else [],
        "for_vertical": [args.vertical] if args.vertical else [],
        "scenes": [s.strip() for s in args.scenes.split("、") if s.strip()],
        "pattern": args.pattern.strip(),
        "validation_rule": args.validation_rule.strip(),
        "source": args.source.strip(),
        "samples": args.samples,
        "extracted_at": datetime.date.today().isoformat(),
        "note": args.note.strip(),
    })
    lib["formulas"] = rows

    accounts = lib.get("accounts", [])
    if args.account.strip() and not any(a.get("account") == args.account.strip() for a in accounts):
        accounts.append({
            "account": args.account.strip(),
            "platform": args.platform,
            "homepage": args.homepage.strip(),
            "added": datetime.date.today().isoformat(),
        })
        lib["accounts"] = accounts
    lib["updated"] = datetime.date.today().isoformat()
    save(lib)
    print("已入库 [%s] %s（样本 %d 篇）" % (fid, args.name, args.samples))
    print("  来源：%s" % args.source)
    print("  提醒：这条只能用来套结构，写内容时要用自己的素材。")
    return 0


def cmd_verify(args):
    lib = load()
    rows = lib.get("formulas", [])
    errs = []
    seen = set()
    for f in rows:
        fid = f.get("id", "?")
        for k in ("id", "name", "pattern", "source", "for_platform"):
            if k not in f:
                errs.append("%s 缺字段 %s" % (fid, k))
        if fid in seen:
            errs.append("%s id 重复" % fid)
        seen.add(fid)
        bad = hit_bad(f.get("pattern", "") + " " + f.get("name", ""))
        if bad:
            errs.append("%s 疑似抄内容，命中：%s" % (fid, "、".join(bad)))
        if not (f.get("source") or "").strip():
            errs.append("%s source 为空（必须交代这条结构从哪来）" % fid)
        # SF- 是外部对标抽的，必须交代「看了几篇」；INT- 是技能自带文档沉淀，本来就没有采样对象
        if fid.startswith("SF-") and f.get("samples", 0) < 1:
            errs.append("%s samples < 1（外部对标必须交代从几篇作品归纳出来）" % fid)
    if errs:
        print("[校验失败] %d 处：" % len(errs))
        for e in errs:
            print("  - " + e)
        return 1
    print("[校验通过] %d 条结构公式，均为「怎么搭」的抽象，无原内容搬运。" % len(rows))
    print("内部沉淀 %d 条 / 外部对标 %d 条"
          % (len([f for f in rows if not f.get("id", "").startswith("SF-")]),
             len([f for f in rows if f.get("id", "").startswith("SF-")])))
    return 0


def main():
    ap = argparse.ArgumentParser(description="对标账号结构公式库（只抽结构）")
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True

    sub.add_parser("template", help="打印空模板").set_defaults(func=cmd_template)

    p = sub.add_parser("list")
    p.add_argument("--platform", choices=PLATFORMS)
    p.add_argument("--vertical")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("use", help="写稿前取可用结构")
    p.add_argument("--platform", required=True, choices=PLATFORMS)
    p.add_argument("--vertical")
    p.set_defaults(func=cmd_use)

    p = sub.add_parser("show")
    p.add_argument("--id", required=True)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("add", help="新增外部对标结构公式")
    p.add_argument("--platform", required=True, choices=PLATFORMS)
    p.add_argument("--vertical", default="")
    p.add_argument("--account", required=True, help="对标账号名")
    p.add_argument("--homepage", default="", help="用户提供的主页链接")
    p.add_argument("--name", required=True)
    p.add_argument("--pattern", required=True, help="结构：一块干什么 → 下一块干什么 → 结尾钩子")
    p.add_argument("--source", required=True, help="出处：链接来源 + 谁核对的")
    p.add_argument("--samples", type=int, required=True, help="从几篇作品里归纳出来的")
    p.add_argument("--scenes", default="", help="适合场景，顿号分隔")
    p.add_argument("--validation-rule", dest="validation_rule", default="", help="套这条的硬条件")
    p.add_argument("--format", default="", help="图文 / 短视频 / 短文案")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_add)

    sub.add_parser("verify", help="完整性 + 反抄袭红线校验").set_defaults(func=cmd_verify)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main() or 0)
