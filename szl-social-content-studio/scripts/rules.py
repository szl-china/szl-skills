# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
"""平台规则 / 算法口径库维护工具   szl-social-content-studio 技能 · 方向2

用法：
  python scripts/rules.py check                      90 天过期体检（默认全平台）
  python scripts/rules.py check --platform xhs --json
  python scripts/rules.py list   [--platform xhs] [--source-type official|folk]
  python scripts/rules.py search 关键词
  python scripts/rules.py add    --platform douyin --topic "标题" --source-type official
                                 --source "《xxx》2026-06-15" --confidence high --claim "……"
  python scripts/rules.py remove --id xhs-003 --reason "官方已废止"   退休归档
  python scripts/rules.py verify                       结构校验
  python scripts/rules.py refresh --id douyin-001     核实后把「上次核实日」置为今天
  python scripts/rules.py stats                       库概况

约定（用户 2026-10-08 定）：
  official = 平台官方明文（规则中心 / 公告）
  folk     = 民间实操口径，必须写 source 出处
  90 天过期按「上次核实日 last_verified」计算，不按规则发布日
"""
import argparse
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIB = os.path.join(ROOT, "rules", "platform-rules.json")
TODAY = datetime.date.today()
PLATFORMS = ["all", "xhs", "douyin", "moments", "zhihu"]
CN = {"all": "全平台", "xhs": "小红书", "douyin": "抖音/视频号", "moments": "朋友圈/微博", "zhihu": "知乎"}


def load():
    if not os.path.isfile(LIB):
        print("[参数/输入错误] 规则库不存在：%s" % LIB)
        sys.exit(2)
    with io.open(LIB, encoding="utf-8") as f:
        return json.load(f)


def save(lib):
    tmp = LIB + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(lib, f, ensure_ascii=False, indent=2)
    os.replace(tmp, LIB)


def to_date(s):
    if not s or s == "unknown":
        return None
    try:
        return datetime.date(*[int(x) for x in s.split("-")])
    except ValueError:
        return None


def calc_review_by(last_verified, days):
    d = to_date(last_verified)
    if not d:
        return "unknown"
    return (d + datetime.timedelta(days=days)).isoformat()


def age_days(item):
    rb = to_date(item.get("review_by", "unknown"))
    if not rb:
        return None
    return (rb - TODAY).days


def fmt_line(item):
    left = age_days(item)
    if left is None:
        tag = "待补核实日"
    elif left < 0:
        tag = "已过期 %d 天" % -left
    elif left <= 14:
        tag = "临期 剩 %d 天" % left
    else:
        tag = "有效 剩 %d 天" % left
    return "  [%s] %s | %s | %s | %s | %s" % (
        item.get("id", "-"),
        CN.get(item.get("platform"), item.get("platform")),
        item.get("topic", ""),
        "%s/%s" % (item.get("source_type"), item.get("confidence")),
        item.get("last_verified", "?"),
        tag,
    )


def cmd_check(args):
    lib = load()
    days = lib.get("freshness_days", 90)
    rules = lib.get("rules", [])
    if args.platform:
        rules = [r for r in rules if r.get("platform") == args.platform or r.get("platform") == "all"]

    expired, soon, ok, nodate = [], [], [], []
    for r in rules:
        left = age_days(r)
        if left is None:
            nodate.append(r)
        elif left < 0:
            expired.append((left, r))
        elif left <= 14:
            soon.append((left, r))
        else:
            ok.append(r)

    if args.json:
        print(json.dumps({
            "today": TODAY.isoformat(),
            "freshness_days": days,
            "expired": [r["id"] for _, r in sorted(expired)],
            "expiring_soon": [r["id"] for _, r in sorted(soon)],
            "valid": [r["id"] for r in ok],
            "unknown_date": [r["id"] for r in nodate],
        }, ensure_ascii=False, indent=2))
        return 1 if expired else 0

    print("90 天过期体检（%s，门槛 %d 天，按 last_verified 计算）" % (TODAY.isoformat(), days))
    print("-" * 78)
    print("已过期 %d 条 / 14 天内到期 %d 条 / 有效 %d 条 / 日期未知 %d 条"
          % (len(expired), len(soon), len(ok), len(nodate)))
    if expired:
        print("\n【必须复核后才能当依据用】")
        for _, r in sorted(expired):
            print(fmt_line(r))
            print("     来源：%s" % r.get("source", "")[:70])
    if soon:
        print("\n【即将到期】")
        for _, r in sorted(soon):
            print(fmt_line(r))
    if nodate:
        print("\n【日期未知（updated=unknown 且无核实日，建议补该规则的生效日或核实日）】")
        for r in nodate:
            print(fmt_line(r))
    print("-" * 78)
    if expired:
        print("处理办法：联网核实后跑 python scripts/rules.py refresh --id <id> 置新核实日；"
              "已失效的规则直接删条目并在 CHANGELOG.md 记一笔。")
    return 1 if expired else 0


def cmd_stats(args):
    lib = load()
    rules = lib.get("rules", [])
    print("规则库：%s" % LIB)
    print("共 %d 条，freshness_days=%s，最后更新 %s" % (len(rules), lib.get("freshness_days"), lib.get("updated")))
    print("-" * 78)
    for p in PLATFORMS:
        sub = [r for r in rules if r.get("platform") == p]
        if not sub:
            continue
        off = sum(1 for r in sub if r.get("source_type") == "official")
        fk = sum(1 for r in sub if r.get("source_type") == "folk")
        exp = sum(1 for r in sub if (age_days(r) is not None and age_days(r) < 0))
        print("%-12s %2d 条  官方 %2d / 民间 %2d  已过期 %d" % (CN[p], len(sub), off, fk, exp))
    low = sum(1 for r in rules if r.get("confidence") == "low")
    nov = sum(1 for r in rules if not r.get("evidence_url"))
    print("-" * 78)
    print("confidence=low %d 条（经验值，不进机械校验）；无官方直链 %d 条" % (low, nov))


def cmd_list(args):
    lib = load()
    for r in lib.get("rules", []):
        if args.platform and r.get("platform") != args.platform:
            continue
        if args.source_type and r.get("source_type") != args.source_type:
            continue
        print(fmt_line(r))
        print("     规则：%s" % r.get("claim", "")[:120])
        print("     动作：%s" % r.get("action", "")[:120])


def cmd_search(args):
    lib = load()
    kw = args.keyword
    hit = [r for r in lib.get("rules", [])
           if kw in json.dumps(r, ensure_ascii=False)]
    if not hit:
        print("没搜到含「%s」的规则" % kw)
        return
    print("命中 %d 条：" % len(hit))
    for r in hit:
        print(fmt_line(r))
        print("     规则：%s" % r.get("claim", ""))
        print("     动作：%s" % r.get("action", ""))
        if r.get("evidence_url"):
            print("     直链：%s" % r["evidence_url"])


def cmd_refresh(args):
    lib = load()
    n = 0
    for r in lib.get("rules", []):
        if args.id and r.get("id") != args.id:
            continue
        if args.platform and r.get("platform") != args.platform:
            continue
        r["last_verified"] = TODAY.isoformat()
        r["review_by"] = calc_review_by(r["last_verified"], lib.get("freshness_days", 90))
        n += 1
    if not n:
        print("[参数/输入错误] 没有匹配的条目（--id=%s）" % args.id)
        return 2
    lib["updated"] = TODAY.isoformat()
    save(lib)
    print("已置新核实日 %d 条，下次到期：%s"
          % (n, calc_review_by(TODAY.isoformat(), lib.get("freshness_days", 90))))


def cmd_add(args):
    lib = load()
    if args.source_type not in ("official", "folk"):
        print("[参数/输入错误] --source-type 只能是 official 或 folk")
        return 2
    if args.confidence not in ("high", "medium", "low"):
        print("[参数/输入错误] --confidence 只能是 high / medium / low")
        return 2
    if not args.source.strip():
        print("[参数/输入错误] --source 出处不能为空（民间口径尤其必须写出处）")
        return 2
    if args.source_type == "folk" and args.confidence == "high":
        print("[参数/输入错误] 民间口径不能标 confidence=high（high 只给能拿到官方原文的条目）")
        return 2

    rules = lib.get("rules", [])
    same = [r for r in rules if r.get("platform") == args.platform]
    nid = "%s-%03d" % (args.platform, len(same) + 1)
    while any(r.get("id") == nid for r in rules):
        n = int(nid.split("-")[1]) + 1
        nid = "%s-%03d" % (args.platform, n)

    lv = args.last_verified or TODAY.isoformat()
    rules.append({
        "id": nid,
        "platform": args.platform,
        "topic": args.topic,
        "claim": args.claim,
        "source_type": args.source_type,
        "source": args.source,
        "evidence_url": args.evidence_url,
        "updated": lv if args.source_type == "official" else "unknown",
        "confidence": args.confidence,
        "action": args.action,
        "last_verified": lv,
        "review_by": calc_review_by(lv, lib.get("freshness_days", 90)),
    })
    lib["rules"] = rules
    lib["updated"] = TODAY.isoformat()
    save(lib)
    print("已入库 [%s] %s / %s，复核截止 %s"
          % (nid, CN.get(args.platform), args.topic, rules[-1]["review_by"]))


def cmd_verify(args):
    lib = load()
    rules = lib.get("rules", [])
    errs = []
    seen = {}
    for i, r in enumerate(rules, 1):
        rid = r.get("id", "(无 id)")
        for k in ("id", "platform", "topic", "claim", "source_type", "source",
                  "confidence", "action", "last_verified", "review_by"):
            if k not in r:
                errs.append("%s 缺字段 %s" % (rid, k))
        if r.get("platform") not in PLATFORMS:
            errs.append("%s platform 非法：%r" % (rid, r.get("platform")))
        if r.get("source_type") not in ("official", "folk"):
            errs.append("%s source_type 非法：%r" % (rid, r.get("source_type")))
        if not (r.get("source") or "").strip():
            errs.append("%s source 为空（出处不能空）" % rid)
        if r.get("source_type") == "folk" and r.get("confidence") == "high":
            errs.append("%s 民间口径不得标 high" % rid)
        if r.get("confidence") not in ("high", "medium", "low"):
            errs.append("%s confidence 非法：%r" % (rid, r.get("confidence")))
        if to_date(r.get("last_verified", "")) is None:
            errs.append("%s last_verified 不是合法日期：%r" % (rid, r.get("last_verified")))
        key = (r.get("platform"), r.get("topic"))
        if key in seen:
            errs.append("%s 与 %s 重复" % (rid, seen[key]))
        seen[key] = rid
    if errs:
        print("[校验失败] %d 处：" % len(errs))
        for e in errs:
            print("  - " + e)
        return 1
    print("[校验通过] %d 条规则：字段齐全、民间口径均带出处且未误标 high、无重复。"
          % len(rules))
    return 0


def cmd_remove(args):
    """退休一条规则：从库里摘除，原文连同理由追加进 retired.jsonl 留存备查。"""
    lib = load()
    rules = lib.get("rules", [])
    hit = [r for r in rules if r.get("id") == args.id]
    if not hit:
        print("[参数/输入错误] 库里没有 id 为 %s 的规则。先跑 stats/list 确认 id。" % args.id)
        return 2
    if not args.reason.strip():
        print("[参数/输入错误] --reason 不能为空：删东西必须留下为什么删。")
        return 2
    rec = dict(hit[0])
    rec["retired_at"] = TODAY.isoformat()
    rec["retire_reason"] = args.reason.strip()
    arc = os.path.join(ROOT, "rules", "retired.jsonl")
    with io.open(arc, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    lib["rules"] = [r for r in rules if r.get("id") != args.id]
    save(lib)
    print("已退休 [%s] %s / %s" % (args.id, CN.get(rec.get("platform"), "?"), rec.get("topic")))
    print("  理由：%s" % rec["retire_reason"])
    print("  原文已归档到 rules/retired.jsonl（不物理删除，随时可捞回来）")
    print("  库内剩余 %d 条" % len(lib["rules"]))
    return 0


def main():
    ap = argparse.ArgumentParser(description="平台规则 / 算法口径库维护工具")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("check", help="90 天过期体检")
    p.add_argument("--platform", choices=PLATFORMS)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("stats", help="库概况")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("list", help="列条目")
    p.add_argument("--platform", choices=PLATFORMS)
    p.add_argument("--source-type", dest="source_type", choices=["official", "folk"])
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("search", help="全文搜")
    p.add_argument("keyword")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("add", help="新增规则")
    p.add_argument("--platform", required=True, choices=PLATFORMS)
    p.add_argument("--topic", required=True)
    p.add_argument("--claim", required=True, help="规则原文内容")
    p.add_argument("--source-type", dest="source_type", required=True, choices=["official", "folk"])
    p.add_argument("--source", required=True, help="出处：官方文件名 / 民间口径来源")
    p.add_argument("--evidence-url", dest="evidence_url", default="", help="官方直链，没有就留空")
    p.add_argument("--confidence", required=True, choices=["high", "medium", "low"])
    p.add_argument("--action", required=True, help="写稿/发布时要做什么")
    p.add_argument("--last-verified", dest="last_verified", default="")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("verify", help="结构校验")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("remove", help="退休归档（原文进 retired.jsonl）")
    p.add_argument("--id", required=True, help="要退休的规则 id，如 xhs-003")
    p.add_argument("--reason", required=True, help="为什么退休：凭一句话說不清就别删")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("refresh", help="核实后置新核实日")
    p.add_argument("--id", default="")
    p.add_argument("--platform", choices=PLATFORMS)
    p.set_defaults(func=cmd_refresh)

    args = ap.parse_args()
    if not getattr(args, "func", None):
        ap.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main() or 0)
