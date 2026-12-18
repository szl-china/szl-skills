# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
"""版本号管理 —— szl-social-content-studio 技能

规则（用户 2026-09-29 定，所有技能照此办）：
  1. **版本号唯一权威来源是 SKILL.md frontmatter 的 version 字段**，其他任何地方都从这里同步。
  2. 每改一次技能就必须升版本：常规改动次版本 +1（V2.0 → V2.1）；结构性或破坏性变更主版本 +1（--major，V2.0 → V3.0）。
  3. bump 必须带 --note 说明改了什么，写进 CHANGELOG.md。

用法：
  python scripts/bump_version.py --show
  python scripts/bump_version.py --note "修了 xx"            # 次版本 +1
  python scripts/bump_version.py --major --note "改了结构"     # 主版本 +1
  python scripts/bump_version.py --note "xx" --dry-run        # 只看不写
"""
import argparse
import datetime
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL_MD = os.path.join(ROOT, "SKILL.md")
CHANGELOG = os.path.join(ROOT, "CHANGELOG.md")
DISPLAY_NAME = "szl-social-content-studio"

# 需要跟着版本号同步的地方（文件, 用于匹配的正则, 替换模板）
SYNC_TARGETS = [
    (os.path.join(ROOT, "rules", "platform-rules.json"), r'"skill_version":\s*"[^"]*"', '"skill_version": "{v!s}"'),
]


def read_frontmatter_version():
    if not os.path.isfile(SKILL_MD):
        print("[参数/输入错误] 找不到 SKILL.md：%s" % SKILL_MD)
        sys.exit(2)
    with io.open(SKILL_MD, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if not lines or lines[0].strip() != "---":
        print("[格式错误] SKILL.md 第一段必须是 frontmatter（开头 ---）")
        sys.exit(2)
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            break
        if lines[i].startswith("version:"):
            return lines[i].split(":", 1)[1].strip()
    print("[格式错误] SKILL.md frontmatter 里没有 version 字段")
    sys.exit(2)


def parse_ver(v):
    m = re.match(r"^(\d+)\.(\d+)$", v.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def next_ver(v, major):
    p = parse_ver(v)
    if not p:
        print("[格式错误] 版本号应为 主.次 形式（如 2.0），当前是 %r" % v)
        sys.exit(2)
    return "%d.0" % (p[0] + 1) if major else "%d.%d" % (p[0], p[1] + 1)


def scan_hits(ver):
    """扫一遍全技能目录，看哪些文件里出现了版本号（用于 --show 的一致性体检）。"""
    hits = []
    skip_dirs = {"__pycache__", ".git"}
    pat = re.compile(r"V?%s" % re.escape(ver))
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fn in files:
            if fn.endswith((".pyc", ".zip")) or fn == os.path.basename(__file__):
                continue
            path = os.path.join(root, fn)
            try:
                txt = io.open(path, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            n = len(pat.findall(txt))
            if n:
                hits.append((os.path.relpath(path, ROOT), n))
    return sorted(hits)


def cmd_show(args):
    v = read_frontmatter_version()
    print("版本权威来源 = SKILL.md frontmatter：V%s" % v)
    print("-" * 70)
    print("%-42s %s" % ("文件", "出现次数"))
    for f, n in scan_hits(v):
        print("%-42s %d" % (f, n))
    print("-" * 70)
    for path, pat, tpl in SYNC_TARGETS:
        if not os.path.isfile(path):
            continue
        txt = io.open(path, encoding="utf-8").read()
        m = re.search(pat, txt)
        cur = m.group(0) if m else "(无)"
        want = tpl.format(v=v)
        print("%-42s %s  %s" % (os.path.relpath(path, ROOT), cur, "√一致" if cur == want else "×应为 " + want))
    return 0


def cmd_bump(args):
    cur = read_frontmatter_version()
    new = next_ver(cur, args.major)
    today = datetime.date.today().isoformat()

    if args.dry_run:
        print("[dry-run] 版本将从 V%s 升到 V%s" % (cur, new))
        print("[dry-run] CHANGELOG 将新增：")
        print("## V%s（%s）\n- %s" % (new, today, args.note))
        return 0

    # 1) SKILL.md frontmatter
    txt = io.open(SKILL_MD, encoding="utf-8").read()
    txt2 = re.sub(r"(^version:\s*).*$", r"\g<1>" + new, txt, count=1, flags=re.M)
    if txt2 == txt:
        print("[执行错误] frontmatter 版本替换失败，检查 SKILL.md 格式")
        return 1
    tmp = SKILL_MD + ".tmp"
    io.open(tmp, "w", encoding="utf-8", newline="\n").write(txt2)
    os.replace(tmp, SKILL_MD)

    # 2) 同步目标
    for path, pat, tpl in SYNC_TARGETS:
        if not os.path.isfile(path):
            continue
        t = io.open(path, encoding="utf-8").read()
        t2 = re.sub(pat, tpl.format(v=new), t)
        tmp = path + ".tmp"
        io.open(tmp, "w", encoding="utf-8", newline="\n").write(t2)
        os.replace(tmp, path)

    # 3) CHANGELOG
    head = io.open(CHANGELOG, encoding="utf-8").read() if os.path.isfile(CHANGELOG) else "\ufeff# 更新日志\n"
    entry = "\n## V%s（%s）\n- %s\n" % (new, today, args.note)
    anchor = "\n## V"
    idx = head.find(anchor)
    if idx == -1:
        out = head.rstrip("\n") + "\n" + entry
    else:
        out = head[:idx].rstrip("\n") + entry + "\n" + head[idx + 1:].lstrip("\n")
    tmp = CHANGELOG + ".tmp"
    io.open(tmp, "w", encoding="utf-8", newline="\n").write(out)
    os.replace(tmp, CHANGELOG)

    print("版本号：V%s → V%s" % (cur, new))
    print("已同步：SKILL.md frontmatter、CHANGELOG.md、%s"
          % "、".join(os.path.relpath(p, ROOT) for p, _, _ in SYNC_TARGETS if os.path.isfile(p)))
    print("备注：%s" % args.note)
    print("打包：python scripts/package.py → %s_V%s.zip" % (DISPLAY_NAME, new))
    return 0


def main():
    ap = argparse.ArgumentParser(description="版本号管理（权威来源 = SKILL.md frontmatter）")
    ap.add_argument("--show", action="store_true", help="体检：版本一致性")
    ap.add_argument("--major", action="store_true", help="主版本 +1（结构性/破坏性变更）")
    ap.add_argument("--dry-run", action="store_true", help="只看不写")
    ap.add_argument("--note", default="", help="这次改了什么（bump 时必填，写进 CHANGELOG）")
    args = ap.parse_args()

    if args.show:
        return cmd_show(args)
    if not args.note.strip():
        print("[参数/输入错误] bump 必须带 --note \"这次改了什么\"，否则 CHANGELOG 没法交代")
        return 2
    return cmd_bump(args)


if __name__ == "__main__":
    sys.exit(main())
