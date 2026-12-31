#!/usr/bin/env python3
"""dkb.py — 领域知识大脑公开版小工具。

经验卡的一站式命令行：建卡 / 校验 / 状态流转 / 检索 / 命中 / 速查表 / 体检。
数据就是磁盘上的 Markdown 文件，不依赖数据库、不依赖网络。

子命令：
  new       从模板建一张候选卡（candidate）
  check     校验卡片格式（四节 / 正文≤20 行 / 检查点三行 / 日期 / id 唯一）
  state     四态流转：candidate → injected → used → effective（只能一步步往前）
  search    按关键词检索已生效的卡，输出 top-N 摘要（总长 ≤ 650 字符）
  show      看一张卡的全文
  hit       给一张卡记一次命中
  quickref  生成速查表 QUICKREF.md
  audit     体检：不合规 / 超配额 / 冷卡 / 过期
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

TYPES = {
    "requirement": "需求分析",
    "troubleshooting": "问题排查",
    "governance": "技术治理",
    "domain": "业务沉淀",
    "testing": "测试经验",
}
STATES = ["candidate", "injected", "used", "effective"]
SECTIONS = ["结论", "边界", "核心节", "检查点"]
REQUIRED_META = ["id", "title", "type", "status", "created", "verified", "triggers"]
META_ORDER = ["id", "title", "type", "status", "created", "verified", "triggers",
              "hits", "last_hit", "approved_by", "approved_on"]

MAX_BODY_LINES = 20
QUOTA_TOTAL = 50
QUOTA_PER_TYPE = 8
QUOTA_QUICKREF_ROWS = 50
COLD_DAYS = 90
STALE_DAYS = 180
SUMMARY_CHARS = 650
DEFAULT_TOP = 3

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def today_str(args):
    return args.today or date.today().isoformat()


def days_between(old, today):
    try:
        y, m, d = (int(x) for x in old.split("-"))
        ty, tm, td = (int(x) for x in today.split("-"))
        return (date(ty, tm, td) - date(y, m, d)).days
    except ValueError:
        return None


def parse_card(path):
    text = Path(path).read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("缺少 frontmatter（文件开头要用 --- 包一段 key: value）")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter 没有闭合的 ---")
    meta = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"frontmatter 这一行不是 key: value：{line}")
        key, val = line.split(":", 1)
        meta[key.strip()] = val.strip()
    body = text[end + 4:].lstrip("\n")
    return meta, body


def render_card(meta, body):
    keys = [k for k in META_ORDER if k in meta]
    keys += [k for k in meta if k not in META_ORDER]
    out = ["---"]
    for key in keys:
        out.append(f"{key}: {meta.get(key, '')}")
    out.append("---")
    out.append("")
    out.append(body.rstrip("\n"))
    out.append("")
    return "\n".join(out)


def cards_root(kb):
    return Path(kb) / "cards"


def iter_cards(kb):
    root = cards_root(kb)
    if not root.is_dir():
        return []
    return sorted(p for p in root.glob("*/*.md") if p.is_file())


def card_id_of(path):
    try:
        meta, _ = parse_card(path)
        return meta.get("id", "")
    except ValueError:
        return ""


def find_card(kb, card_id):
    for path in iter_cards(kb):
        if card_id_of(path) == card_id:
            return path
    raise SystemExit(f"找不到卡：{card_id}")


def section_text(body, name):
    m = re.search(rf"^##\s+{name}\s*$", body, re.M)
    if not m:
        return ""
    rest = body[m.end():]
    nxt = re.search(r"^##\s+", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def first_line(text):
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def validate_card(meta, body):
    issues = []
    for key in REQUIRED_META:
        if not meta.get(key):
            issues.append(f"缺字段 {key}")
    if meta.get("type") and meta["type"] not in TYPES:
        issues.append(f"type 不在五类之内：{meta['type']}（可选：{', '.join(TYPES)}）")
    if meta.get("status") and meta["status"] not in STATES:
        issues.append(f"status 不在四态之内：{meta['status']}（可选：{' → '.join(STATES)}）")
    for key in ("created", "verified", "last_hit"):
        val = meta.get(key, "")
        if val and not DATE_RE.match(val):
            issues.append(f"{key} 不是 YYYY-MM-DD：{val}")
    for sec in SECTIONS:
        if not re.search(rf"^##\s+{sec}\s*$", body, re.M):
            issues.append(f"缺章节「## {sec}」")
    nonempty = [line for line in body.splitlines() if line.strip()]
    if len(nonempty) > MAX_BODY_LINES:
        issues.append(f"正文 {len(nonempty)} 行，超过上限 {MAX_BODY_LINES} 行（一卡一决策）")
    if re.search(r"^##\s+检查点\s*$", body, re.M):
        lines = [line.strip() for line in section_text(body, "检查点").splitlines() if line.strip()]
        if len(lines) != 3:
            issues.append(f"检查点要正好三行（阶段 / 动作 / 判据），现在是 {len(lines)} 行")
        for word in ("阶段", "动作", "判据"):
            if not any(word in line for line in lines):
                issues.append(f"检查点缺「{word}」一行")
    placeholders = placeholder_lines(body)
    if placeholders:
        issues.append(f"还有 {len(placeholders)} 处模板占位文字没改（如：{placeholders[0][:30]}）")
    return issues


def placeholder_lines(body):
    out = []
    for line in body.splitlines():
        s = line.strip().lstrip("-*").strip()
        if s.startswith("（") and s.endswith("）"):
            out.append(s)
    return out


def cmd_new(args):
    if args.type not in TYPES:
        raise SystemExit(f"type 不在五类之内：{args.type}（可选：{', '.join(TYPES)}）")
    title = (args.title or "").strip()
    if not title:
        raise SystemExit("--title 不能为空")
    kb = Path(args.kb)
    target_dir = cards_root(kb) / args.type
    target_dir.mkdir(parents=True, exist_ok=True)
    nums = []
    for path in iter_cards(kb):
        m = re.match(r"KB-(\d+)$", card_id_of(path))
        if m:
            nums.append(int(m.group(1)))
    new_id = f"KB-{(max(nums) if nums else 0) + 1:04d}"
    template = TEMPLATES_DIR / f"{args.type}.md"
    body = template.read_text(encoding="utf-8") if template.exists() else "## 结论\n\n## 边界\n\n## 核心节\n\n## 检查点\n"
    meta = {
        "id": new_id,
        "title": title,
        "type": args.type,
        "status": "candidate",
        "created": today_str(args),
        "verified": today_str(args),
        "triggers": (args.triggers or "").strip(),
        "hits": "0",
        "last_hit": "",
    }
    path = target_dir / f"{new_id}.md"
    path.write_text(render_card(meta, body), encoding="utf-8")
    print(f"新建候选卡 {new_id} -> {path}")
    print("下一步：改好占位文字 → dkb.py check --kb <目录> → 确认后 dkb.py state --kb <目录> --id "
          f"{new_id} --to injected --by <确认人>")
    return 0


def cmd_check(args):
    kb = Path(args.kb)
    all_cards = iter_cards(kb)
    seen = {}
    for path in all_cards:
        try:
            meta, _ = parse_card(path)
        except ValueError:
            continue
        cid = meta.get("id", "")
        if cid:
            seen.setdefault(cid, []).append(path)

    targets = [find_card(kb, args.id)] if args.id else all_cards
    if not targets:
        print(f"没有卡：{cards_root(kb)} 下没有 *.md")
        return 0

    bad = 0
    for path in targets:
        try:
            meta, body = parse_card(path)
        except ValueError as exc:
            print(f"FAIL {path}\n  - {exc}")
            bad += 1
            continue
        issues = validate_card(meta, body)
        cid = meta.get("id", "?")
        if len(seen.get(cid, [])) > 1:
            issues.append(f"id 重复：{cid} 出现在 {len(seen[cid])} 个文件里")
        if issues:
            bad += 1
            print(f"FAIL {cid} ({path})")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print(f"PASS {cid} ({path})")
    if bad:
        print(f"共 {len(targets)} 张卡，{bad} 张不合规")
        return 1
    print(f"共 {len(targets)} 张卡，全部合规")
    return 0


def cmd_state(args):
    if args.to not in STATES:
        raise SystemExit(f"状态只能是 {' / '.join(STATES)}")
    path = find_card(Path(args.kb), args.id)
    meta, body = parse_card(path)
    cur = meta.get("status", "")
    if cur not in STATES:
        raise SystemExit(f"{args.id} 的 status 不合法：{cur}")
    ci, ti = STATES.index(cur), STATES.index(args.to)
    if ti <= ci:
        raise SystemExit(f"状态只能往前走：{cur} → {args.to} 不允许（顺序 {' → '.join(STATES)}）")
    if ti != ci + 1:
        raise SystemExit(f"状态一次只能走一步：{cur} 的下一步是 {STATES[ci + 1]}")
    if args.to == "injected":
        if not args.by:
            raise SystemExit("转 injected 要带 --by <确认人>：这一步是人工闸门")
        meta["approved_by"] = args.by
        meta["approved_on"] = today_str(args)
    meta["status"] = args.to
    path.write_text(render_card(meta, body), encoding="utf-8")
    print(f"{args.id}: {cur} → {args.to}")
    if args.to == "injected":
        print("提示：跑 dkb.py quickref --kb <目录> 刷新速查表")
    return 0


def active_cards(kb):
    out = []
    for path in iter_cards(kb):
        try:
            meta, body = parse_card(path)
        except ValueError:
            continue
        if meta.get("status") in ("injected", "used", "effective"):
            out.append((path, meta, body))
    return out


def cmd_search(args):
    if args.top < 1:
        raise SystemExit("--top 至少是 1")
    terms = [t for t in re.split(r"[\s,，、;；]+", args.query or "") if t]
    if not terms:
        raise SystemExit("--query 不能为空")
    kb = Path(args.kb)
    pool = active_cards(kb)
    scored = []
    for _, meta, body in pool:
        title = meta.get("title", "")
        triggers = meta.get("triggers", "")
        score = 0
        for term in terms:
            if term in title:
                score += 3
            if term in triggers:
                score += 2
            if term in body:
                score += 1
        if score > 0:
            scored.append((score, meta.get("id", ""), title, first_line(section_text(body, "结论"))))
    scored.sort(key=lambda row: (-row[0], row[1]))
    top = scored[: args.top]
    if not top:
        print(f"没有命中（库里有 {len(pool)} 张已生效卡）。可先看速查表：dkb.py quickref --kb {kb}")
        return 0
    print(f"命中 {len(top)} 张（只给摘要；看全文：dkb.py show --kb {kb} --id <编号>）")
    used = 0
    for _, cid, title, conclusion in top:
        line = f"{cid} | {title} | {conclusion or '（没有结论）'}"
        remain = SUMMARY_CHARS - used
        if remain <= 0:
            break
        if len(line) > remain:
            line = line[: max(remain - 1, 0)] + "…" if remain > 1 else ""
        print(line)
        used += len(line) + 1
    return 0


def cmd_show(args):
    path = find_card(Path(args.kb), args.id)
    print(path.read_text(encoding="utf-8").rstrip("\n"))
    return 0


def cmd_hit(args):
    path = find_card(Path(args.kb), args.id)
    meta, body = parse_card(path)
    try:
        hits = int(meta.get("hits") or 0)
    except ValueError:
        hits = 0
    hits += 1
    meta["hits"] = str(hits)
    meta["last_hit"] = today_str(args)
    path.write_text(render_card(meta, body), encoding="utf-8")
    print(f"{args.id} 命中 +1（共 {hits} 次，last_hit={meta['last_hit']}）")
    return 0


def cmd_quickref(args):
    kb = Path(args.kb)
    rows = []
    for _, meta, _body in active_cards(kb):
        rows.append(f"| {meta.get('id', '')} | {meta.get('title', '')} | {meta.get('triggers', '')} |")
    lines = [
        "# 速查表（自动生成，勿手改）",
        "",
        "> 每卡一行：编号 | 标题 | 场景（触发词）。看详情：dkb.py show --kb <目录> --id <编号>",
        "",
        "| 编号 | 标题 | 场景 |",
        "|---|---|---|",
        *rows,
    ]
    out = kb / "QUICKREF.md"
    kb.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"速查表已生成：{out}（{len(rows)} 张已生效卡）")
    if len(rows) > QUOTA_QUICKREF_ROWS:
        print(f"注意：速查表 {len(rows)} 行，超过配额 {QUOTA_QUICKREF_ROWS} 行，该淘汰了")
        return 1
    return 0


def cmd_audit(args):
    kb = Path(args.kb)
    today = today_str(args)
    stale_days = args.stale_days
    cold_days = COLD_DAYS
    warnings = 0

    print("== 格式 ==")
    all_cards = iter_cards(kb)
    if not all_cards:
        print("（库里没有卡）")
    for path in all_cards:
        try:
            meta, body = parse_card(path)
        except ValueError as exc:
            print(f"FAIL {path}: {exc}")
            warnings += 1
            continue
        issues = validate_card(meta, body)
        if issues:
            warnings += 1
            print(f"FAIL {meta.get('id', '?')} ({path})")
            for issue in issues:
                print(f"  - {issue}")

    print("== 配额 ==")
    per_type = {t: 0 for t in TYPES}
    for path in all_cards:
        try:
            meta, _ = parse_card(path)
        except ValueError:
            continue
        if meta.get("type") in per_type:
            per_type[meta["type"]] += 1
    print(f"总数 {len(all_cards)} / 上限 {QUOTA_TOTAL}")
    for t, n in per_type.items():
        flag = "  ← 超了" if n > QUOTA_PER_TYPE else ""
        if n > QUOTA_PER_TYPE:
            warnings += 1
        print(f"  {t} ({TYPES[t]}) {n} / {QUOTA_PER_TYPE}{flag}")
    if len(all_cards) > QUOTA_TOTAL:
        warnings += 1

    print("== 冷卡（{} 天零命中） ==".format(cold_days))
    cold = 0
    for path in all_cards:
        try:
            meta, _ = parse_card(path)
        except ValueError:
            continue
        status = meta.get("status", "")
        if status not in ("injected", "used", "effective"):
            continue
        last = meta.get("last_hit") or meta.get("created", "")
        age = days_between(last, today)
        if age is not None and age > cold_days:
            cold += 1
            warnings += 1
            print(f"  {meta.get('id', '?')} {meta.get('title', '')}（{last} 起 {age} 天零命中）")
    if not cold:
        print("  没有")

    print(f"== 过期（核对日期超过 {stale_days} 天） ==")
    stale = 0
    for path in all_cards:
        try:
            meta, _ = parse_card(path)
        except ValueError:
            continue
        age = days_between(meta.get("verified", ""), today)
        if age is not None and age > stale_days:
            stale += 1
            warnings += 1
            print(f"  {meta.get('id', '?')} 核对日期 {meta.get('verified', '')}（{age} 天前）")
    if not stale:
        print("  没有")

    print(f"体检完成：{len(all_cards)} 张卡，{warnings} 项告警")
    return 1 if warnings else 0


def build_parser():
    parser = argparse.ArgumentParser(prog="dkb.py", description="领域知识大脑：经验卡命令行")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_common(p):
        p.add_argument("--kb", required=True, help="知识库目录（卡片在 <kb>/cards/<type>/<id>.md）")
        p.add_argument("--today", help="覆盖今天的日期（YYYY-MM-DD，测试用）")

    p = sub.add_parser("new", help="从模板建一张候选卡")
    add_common(p)
    p.add_argument("--type", required=True, help=f"五类之一：{', '.join(TYPES)}")
    p.add_argument("--title", required=True)
    p.add_argument("--triggers", default="", help="场景触发词，逗号分隔")
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("check", help="校验卡片格式")
    add_common(p)
    p.add_argument("--id", help="只查这一张")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("state", help="四态流转（只能一步步往前）")
    add_common(p)
    p.add_argument("--id", required=True)
    p.add_argument("--to", required=True, help="injected / used / effective")
    p.add_argument("--by", help="确认人（转 injected 时必填）")
    p.set_defaults(func=cmd_state)

    p = sub.add_parser("search", help="按关键词检索已生效的卡")
    add_common(p)
    p.add_argument("--query", required=True)
    p.add_argument("--top", type=int, default=DEFAULT_TOP)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("show", help="看一张卡的全文")
    add_common(p)
    p.add_argument("--id", required=True)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("hit", help="给一张卡记一次命中")
    add_common(p)
    p.add_argument("--id", required=True)
    p.set_defaults(func=cmd_hit)

    p = sub.add_parser("quickref", help="生成速查表 QUICKREF.md")
    add_common(p)
    p.set_defaults(func=cmd_quickref)

    p = sub.add_parser("audit", help="体检：格式 / 配额 / 冷卡 / 过期")
    add_common(p)
    p.add_argument("--stale-days", type=int, default=STALE_DAYS)
    p.set_defaults(func=cmd_audit)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
