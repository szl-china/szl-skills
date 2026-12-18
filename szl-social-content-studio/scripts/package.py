# -*- coding: utf-8 -*-
# © 2026 宋忠利（Song Zhongli）· CC BY-NC 4.0（署名-非商业性使用，禁止商用；完整条款见同目录 LICENSE.txt）
"""打包 —— szl-social-content-studio 技能

产物：<技能目录同级>/<技能名>_V<版本>.zip，zip 内根目录就是技能目录本身。

**默认排除 knowledge-base/ 私有资料**（产品手册、公司介绍、价目表、成分表这些你自己喂的资料都在那里，
打包外发会把私有内容一起带出去）。确实要把资料一起打包做备份，显式加 --include-private。

用法：
  python scripts/package.py                      打一个不含私有资料的发布包
  python scripts/package.py --include-private    连 knowledge-base/ 一起打（自留/备份用）
  python scripts/package.py --out-dir D:/放包的位置    指定产物目录
"""
import argparse
import io
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL_MD = os.path.join(ROOT, "SKILL.md")
NAME = os.path.basename(ROOT)

EXCLUDE_DIRS = {"__pycache__", ".git", ".idea", ".vscode"}
EXCLUDE_SUFFIX = {".pyc", ".tmp", ".bak", ".zip"}

# 第三方技能市场（虾评等）按扩展名判类型：无扩展名/白名单外的文件会让整包被拦下。
MARKET_SUFFIX_OK = {".md", ".txt", ".json", ".yaml", ".yml", ".js", ".cjs", ".mjs",
                    ".ts", ".py", ".sh", ".png", ".jpg", ".svg"}


def version():
    with io.open(SKILL_MD, encoding="utf-8") as f:
        for line in f:
            if line.strip() == "---":
                continue
            if line.startswith("version:"):
                return line.split(":", 1)[1].strip()
            if line.startswith("---"):
                break
    print("[格式错误] SKILL.md frontmatter 里读不到 version")
    sys.exit(2)


def should_skip(rel, include_private, market=False):
    parts = rel.replace("\\", "/").split("/")
    if any(p in EXCLUDE_DIRS for p in parts):
        return True
    fn = parts[-1]
    ext = os.path.splitext(fn)[1].lower()
    if ext in EXCLUDE_SUFFIX:
        return True
    if market:
        # 上线包：占位文件、白名单外扩展名一律丢，空 knowledge-base 目录也不要
        if fn.startswith(".") or not ext:
            return True
        if ext not in MARKET_SUFFIX_OK:
            return True
        if len(parts) == 1 and parts[0] == "knowledge-base":
            return True
    if not include_private and parts[0] == "knowledge-base":
        # 保留目录本身以便拿到后用 gitkeep 占位，但不放任何真实资料文件
        return not (len(parts) > 1 and parts[-1] == ".gitkeep")
    return False


def main():
    ap = argparse.ArgumentParser(description="打包技能为 zip")
    ap.add_argument("--include-private", action="store_true", help="把 knowledge-base/ 私有资料也打进去")
    ap.add_argument("--out-dir", default="", help="产物目录，默认技能目录同级")
    ap.add_argument("--market", action="store_true",
                    help="上线第三方技能市场用：丢掉占位文件与白名单外扩展名，并做上线前自检")
    args = ap.parse_args()

    if args.market and args.include_private:
        print("[参数错误] --market 与 --include-private 不能同时用：上线包不允许带私有资料。")
        return 2

    v = version()
    out_dir = args.out_dir or os.path.dirname(ROOT)
    if out_dir and not os.path.isdir(out_dir):
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as e:
            print("[参数/输入错误] 产物目录建不出来：%s（%s）" % (out_dir, e))
            return 2
    dest = os.path.join(out_dir, "%s_V%s.zip" % (NAME, v))

    n = 0
    private = 0
    tmp = dest + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
            for fn in files:
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, ROOT)
                if should_skip(rel, args.include_private, args.market):
                    if rel.replace("\\", "/").startswith("knowledge-base/") and fn != ".gitkeep":
                        private += 1
                    continue
                z.write(full, os.path.join(NAME, rel))
                n += 1
    os.replace(tmp, dest)

    size = os.path.getsize(dest) / 1024.0
    print("产物：%s" % dest)
    print("文件数：%d   体积：%.1f KB   版本：V%s" % (n, size, v))
    if private:
        print("已排除 knowledge-base/ 下的 %d 个私有资料文件（产品/公司/报价/成分表不外发）" % private)
    else:
        print("未发现私有资料文件")
    if not args.include_private:
        print("提示：要连私有资料一起备份，加 --include-private")

    if args.market:
        ok = True
        with zipfile.ZipFile(dest) as z:
            names = z.namelist()
            bad = [x for x in names
                   if os.path.splitext(x)[1].lower() not in MARKET_SUFFIX_OK
                   and not x.endswith("/")]
            if bad:
                ok = False
                print("[上线自检] 有白名单外扩展名：%s" % "、".join(bad[:5]))
            if os.path.join(NAME, "SKILL.md").replace("\\", "/") not in [x.replace("\\", "/") for x in names]:
                ok = False
                print("[上线自检] 包里找不到 %s/SKILL.md" % NAME)
            big = [(x, z.getinfo(x).file_size) for x in names if z.getinfo(x).file_size > 1024 * 1024]
            if big:
                ok = False
                print("[上线自检] 单文件超 1MB：%s" % big[:3])
            if len(names) > 100:
                ok = False
                print("[上线自检] 文件数 %d 超过 100" % len(names))
        if ok:
            print("[上线自检] 通过：扩展名全在白名单内、根结构正确、无超大文件。")
        else:
            print("[上线自检] 未通过，先修再传。")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
