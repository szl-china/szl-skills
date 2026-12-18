# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
"""垂类自动进阶工具（szl-social-content-studio 技能 · 方向1）

核心立场：**垂类配方只能从真实语料里抽，不能由 AI 现编。**
所以本脚本只做三件事 —— 从语料里挖候选词、把候选词带着出处写进配方、检查配方哪儿还是空的。
凡是语料里没有的字段，一律保持 【待补充：<怎么才能搞到>】，脚本不会替你填上假内容。

用法：
  python scripts/vertical.py list                             列出全部垂类配方 + 缺口统计
  python scripts/vertical.py show  --key food                 打印某个配方
  python scripts/vertical.py new   --key camping --name 露营   新建空配方骨架（字段全为待补充）
  python scripts/vertical.py mine  --file 语料.txt [--key food] 从语料挖候选词 → verticals/candidates/*.json
  python scripts/vertical.py import-kb                        从 knowledge-base/ 下的私有资料抽候选词
  python scripts/vertical.py apply --candidates X.json --key food --field 痛点词 --pick 1,3-5
                                                              人工挑过之后再入配方，带出处
  python scripts/vertical.py gap   [--key food]               报缺口：哪些必填字段还没料、需要什么源
"""
import argparse
import datetime
import io
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
VDIR = os.path.join(SKILL_DIR, "verticals")
CDIR = os.path.join(VDIR, "candidates")
KBDIR = os.path.join(SKILL_DIR, "knowledge-base")

# 垂类配方的标准字段：缺任何一个都算「半份配方」，写稿时会露怯
FIELDS = [
    ("人群词", "到底写给谁看：人群身份称呼（如 新手猫奴 / Z世代 / 90后妈妈）"),
    ("痛点词", "消费者侧的难处，不是品牌侧的难处（如 不知道吃什么 / 掉毛粘满沙发）"),
    ("术语品类词", "这个行业内部怎么说话（如 混合猫砂 / K形分化）"),
    ("产品词", "具体品类名（如 猫主粮 / 燕麦奶）"),
    ("场景词", "本地/时段/场合词（探店类尤其重要）"),
    ("标题句式", "可直接套的句式样本（不是行业分析报告那种口吻）"),
    ("内容形态词", "这类内容有哪几种拍法/写法"),
    ("互动钩子", "结尾怎么勾评论"),
    ("合规红线", "该品类的广告法/平台违禁口径"),
    ("可引用数据", "能写进稿子且注明出处的数据"),
]

PAIN_CUES = ["不知道", "不会", "怕", "担心", "麻烦", "烦", "踩雷", "难吃", "难用",
             "后悔", "坑", "崩", "贵", "吃亏", "纠结", "不耐用", "老是", "总是"]
STOP = set("的了是我在有和就不都一一个上也很到说要去你会着没有看好自己这那就但吧呢吗啊与及对为以将于由把被而或还再很更最具此该第其之以及并且因为所以如果可以我们他们它们这个那个什么怎么如何为什么".strip())


def skill_version():
    p = os.path.join(SKILL_DIR, "SKILL.md")
    try:
        with io.open(p, encoding="utf-8") as f:
            for line in f:
                if line.startswith("version:"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return "unknown"


def load_profiles():
    out = {}
    if not os.path.isdir(VDIR):
        return out
    for fn in sorted(os.listdir(VDIR)):
        if fn.endswith(".json"):
            with io.open(os.path.join(VDIR, fn), encoding="utf-8") as f:
                d = json.load(f)
                out[d.get("key", fn[:-5])] = d
    return out


def save_profile(p):
    tmp_p = os.path.join(VDIR, p["key"] + ".json.tmp")
    with io.open(tmp_p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    os.replace(tmp_p, os.path.join(VDIR, p["key"] + ".json"))


def field_status(p, fname):
    blk = p.get("fields", {}).get(fname)
    if not blk:
        return False
    return bool(blk.get("values"))


def cmd_list(profiles, args):
    if not profiles:
        print("还没有垂类配方，用 new 建一个。")
        return 0
    print("%-16s %-10s %-8s %s" % ("key", "名称", "状态", "已填字段 / 缺口"))
    print("-" * 78)
    for k, p in profiles.items():
        filled = [f for f, _ in FIELDS if field_status(p, f)]
        print("%-16s %-10s %-8s %d/%d  缺：%s" % (
            k, p.get("name", ""), p.get("status", "draft"), len(filled), len(FIELDS),
            "、".join(f for f, _ in FIELDS if not field_status(p, f)) or "无"))
    return 0


def cmd_show(profiles, args):
    p = profiles.get(args.key)
    if not p:
        print("[参数/输入错误] 没有 key=%s 的配方，可用 list 查看" % args.key)
        return 2
    print("# %s（%s）  状态：%s  更新：%s" % (p.get("name"), args.key, p.get("status"), p.get("updated")))
    for s in p.get("sources", []):
        print("  · 来源：%s（%s，%s）%s" % (s.get("name"), s.get("type"), s.get("date"), s.get("note", "")))
    print()
    for fname, desc in FIELDS:
        blk = p.get("fields", {}).get(fname, {})
        vals = blk.get("values", [])
        print("## %s —— %s" % (fname, desc))
        if vals:
            print("  值：%s" % "、".join(str(v) for v in vals))
            print("  出处：%s" % blk.get("source", ""))
            if blk.get("note"):
                print("  备注：%s" % blk["note"])
        else:
            print("  【待补充：%s】" % blk.get("todo", "没有语料，需要补该类目的真实材料"))
        print()
    return 0


def cmd_new(profiles, args):
    if not args.key or not args.name:
        print("[参数/输入错误] new 必须给 --key 和 --name")
        return 2
    if args.key in profiles:
        print("[参数/输入错误] key=%s 已存在，用 show 看、apply 补，不要重建覆盖" % args.key)
        return 2
    p = {
        "key": args.key, "name": args.name, "status": "draft",
        "created": datetime.date.today().isoformat(),
        "updated": datetime.date.today().isoformat(),
        "sources": [],
        "fields": {},
    }
    for fname, desc in FIELDS:
        p["fields"][fname] = {"values": [], "source": "", "todo": desc}
    os.makedirs(VDIR, exist_ok=True)
    save_profile(p)
    print("已建骨架 %s（%s），字段全空。下一步：" % (args.name, args.key))
    print("  1) 给它喂语料：python scripts/vertical.py mine --file 你的语料.txt --key %s" % args.key)
    print("  2) 或直接补 downloaded from 资料库：python scripts/vertical.py apply ...")
    return 0


def clean_text(text):
    """抽词前先洗掉噪音：URL、markdown 图片/链接、代码行。

    不洗的话，一篇带配图链接的语料里 top 词会是 https / www / uploads 这类 CDN 域名，
    候选词表直接报废。这是踩过一坑之后加的。
    """
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)          # markdown 图片
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)        # markdown 链接，留文字丢地址
    lines = []
    for l in text.split("\n"):
        s = l.strip()
        if s.startswith("```") or s.startswith("|") or s.startswith("<"):
            continue
        lines.append(l)
    return "\n".join(lines)


def read_corpus(path):
    if os.path.isdir(path):
        texts = []
        for root, _, files in os.walk(path):
            for fn in files:
                if fn.lower().endswith((".md", ".txt")):
                    texts.append(io.open(os.path.join(root, fn), encoding="utf-8", errors="ignore").read())
        return "\n".join(texts), "目录 %s 下 %d 个 md/txt" % (path, len(texts))
    return io.open(path, encoding="utf-8", errors="ignore").read(), path


def mine_text(raw, topn=25):
    """从中文语料里挖候选词。抽得糙没关系 —— 反正要人工挑一遍才准入库。"""
    text = clean_text(raw)
    lines = [l.strip() for l in text.split("\n")]
    zh = re.findall(r"[\u4e00-\u9fa5A-Za-z0-9]{2,8}", text)
    freq = Counter()
    for w in zh:
        if len(w) < 2 or w in STOP:
            continue
        if any(c in STOP for c in w) and len(w) <= 3:
            continue
        freq[w] += 1
    terms = [{"word": w, "freq": c} for w, c in freq.most_common(topn * 3)][:topn]

    quoted = []
    for m in re.finditer(r"[「【《\"“]([^\]」》\"”]{2,20})[」】》\"”]", text):
        quoted.append(m.group(1))
    quoted = [{"word": w, "freq": c} for w, c in Counter(quoted).most_common(15)]

    pain_lines = []
    for l in lines:
        if 8 <= len(l) <= 80 and any(cue in l for cue in PAIN_CUES):
            pain_lines.append(l)
    pain_lines = pain_lines[:20]

    title_lines = []
    for l in lines:
        l2 = l.strip("-*# ").strip()
        if not l2 or len(l2) > 40:
            continue
        if re.search(r"^\d+[个条招式步款]|如何|怎么|指南|拆解|攻略|误区|清单|最全|合集", l2):
            title_lines.append(l2)
    title_lines = list(dict.fromkeys(title_lines))[:20]

    return {"术语品类词候选": terms, "被引号标记的候选": quoted,
            "痛点句候选": pain_lines, "标题句式候选": title_lines}


def cmd_mine(profiles, args):
    if not args.file and not args.dir:
        print("[参数/输入错误] 必须给语料：--file 单个文件，或 --dir 目录（会递归读 md/txt）")
        return 2
    src = args.file or args.dir
    if not os.path.exists(src):
        print("[参数/输入错误] 语料路径不存在：%s" % src)
        return 2
    text, desc = read_corpus(src)
    if len(text.strip()) < 200:
        print("[输入错误] 语料只有 %d 字，太少抽不出东西（至少要几百字真实语料）" % len(text.strip()))
        return 2
    res = mine_text(text, args.top)
    os.makedirs(CDIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    key = args.key or "未指定垂类"
    out = os.path.join(CDIR, "cand_%s_%s.json" % (key, stamp))
    payload = {
        "corpus": desc, "corpus_chars": len(text), "target_key": args.key or "",
        "mined_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "hint": "候选不等于可用，人工挑完再 apply 入库",
        **res,
    }
    with io.open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print("语料：%s（%d 字）" % (desc, len(text)))
    print("候选文件：%s" % out)
    print("-" * 78)
    for grp in ("术语品类词候选", "被引号标记的候选"):
        items = res[grp]
        print("%s %d 条：%s" % (grp, len(items), "、".join("%s(%d)" % (i["word"], i["freq"]) for i in items[:12])))
    print("痛点句候选 %d 条，例：%s" % (len(res["痛点句候选"]), res["痛点句候选"][0][:40] if res["痛点句候选"] else "无"))
    print("标题句式候选 %d 条，例：%s" % (len(res["标题句式候选"]), res["标题句式候选"][0] if res["标题句式候选"] else "无"))
    print("-" * 78)
    print("→ 人工过一遍候选文件，再执行 apply 入库（脚本不会自动替你确认）")
    return 0


def cmd_import_kb(profiles, args):
    if not os.path.isdir(KBDIR):
        print("[参数/输入错误] 私有资料目录不存在：%s" % KBDIR)
        return 2
    return cmd_mine(profiles, argparse.Namespace(file=None, dir=KBDIR, key=args.key, top=args.top))


def parse_pick(s, maxlen):
    """把 '1,3-5' 解析成索引集合（1 起算）。"""
    idx = set()
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            for i in range(int(a), int(b) + 1):
                idx.add(i)
        else:
            idx.add(int(part))
    return sorted(i for i in idx if 1 <= i <= maxlen)


def cmd_apply(profiles, args):
    p = profiles.get(args.key)
    if not p:
        print("[参数/输入错误] 没有 key=%s 的配方（先用 new 建）" % args.key)
        return 2
    if not os.path.isfile(args.candidates):
        print("[参数/输入错误] 候选文件不存在：%s" % args.candidates)
        return 2
    if args.field not in dict(FIELDS):
        print("[参数/输入错误] --field 只能是：%s" % "、".join(f for f, _ in FIELDS))
        return 2
    with io.open(args.candidates, encoding="utf-8") as f:
        cand = json.load(f)

    if args.from_group:
        pool = cand.get(args.from_group)
        if pool is None:
            print("[参数/输入错误] 候选文件里没有分组 %s，可用：%s"
                  % (args.from_group, "、".join(k for k in cand if k.endswith("候选"))))
            return 2
    else:
        pool = [x for grp in ("术语品类词候选", "被引号标记的候选", "痛点句候选", "标题句式候选")
                for x in cand.get(grp, [])]
    flat = [i["word"] if isinstance(i, dict) else i for i in pool]

    if args.pick == "all":
        chosen = flat
    else:
        idx = parse_pick(args.pick, len(flat))
        if not idx:
            print("[参数/输入错误] --pick 没挑中任何一条（候选共 %d 条）" % len(flat))
            return 2
        chosen = [flat[i - 1] for i in idx]

    if not args.source:
        print("[参数/输入错误] 入库必须写 --source 出处（语料文件名 / 资料库节点 id），否则这条词查无可查")
        return 2

    blk = p["fields"].setdefault(args.field, {"values": [], "source": "", "todo": ""})
    exist = set(blk.get("values", []))
    added = [c for c in chosen if c not in exist]
    blk["values"] = exist.union(added) and blk.get("values", []) + added
    blk["source"] = (blk.get("source", "") + " + " if blk.get("source") else "") + args.source
    p["updated"] = datetime.date.today().isoformat()
    save_profile(p)
    print("已把 %d 条写入 %s / %s（去重后新增 %d 条）" % (len(chosen), args.key, args.field, len(added)))
    print("  出处：%s" % blk["source"])
    return 0


def cmd_gap(profiles, args):
    keys = [args.key] if args.key else list(profiles)
    bad_dict = {}
    for k in keys:
        p = profiles.get(k)
        if not p:
            print("[参数/输入错误] 没有 key=%s" % k)
            return 2
        miss = [(f, p.get("fields", {}).get(f, {}).get("todo", "")) for f, _ in FIELDS if not field_status(p, f)]
        print("%s（%s）缺口 %d/%d：" % (p.get("name"), k, len(miss), len(FIELDS)))
        for f, todo in miss:
            print("  - %s缺料 | 需要什么：%s" % (f, todo or "该品类的真实语料"))
    return 0


def main():
    print("szl-social-content-studio V%s · 垂类自动进阶" % skill_version())
    print("-" * 78)
    ap = argparse.ArgumentParser(description="垂类自动进阶工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列配方").set_defaults(func=cmd_list)

    p = sub.add_parser("show", help="看某个配方")
    p.add_argument("--key", required=True)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("new", help="建空配方骨架")
    p.add_argument("--key", required=True)
    p.add_argument("--name", required=True)
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("mine", help="从语料挖候选词")
    p.add_argument("--file", help="语料文件（txt/md）")
    p.add_argument("--dir", help="语料目录（递归读 md/txt）")
    p.add_argument("--key", help="打算落到哪个垂类 key")
    p.add_argument("--top", type=int, default=25, help="候选词条数上限，默认 25")
    p.set_defaults(func=cmd_mine)

    p = sub.add_parser("import-kb", help="从 knowledge-base/ 私有资料抽候选词")
    p.add_argument("--key", help="打算落到哪个垂类 key")
    p.add_argument("--top", type=int, default=25)
    p.set_defaults(func=cmd_import_kb)

    p = sub.add_parser("apply", help="候选词入库（人工挑过之后）")
    p.add_argument("--candidates", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--field", required=True)
    p.add_argument("--pick", required=True, help="序号，如 1,3-5；或 all")
    p.add_argument("--source", required=True, help="出处：语料文件名 / 资料库节点 id")
    p.add_argument("--from-group", help="指定候选分组，默认全部分组合并")
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser("gap", help="报缺口")
    p.add_argument("--key")
    p.set_defaults(func=cmd_gap)

    args = ap.parse_args()
    return args.func(load_profiles(), args)


if __name__ == "__main__":
    sys.exit(main())
