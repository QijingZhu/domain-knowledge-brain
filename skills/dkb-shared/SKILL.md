---
name: "dkb-shared"
description: "领域知识大脑的共享内核：经验卡契约（kb-contract.md）、五类卡片模板、命令行工具 dkb.py。不单独触发，由 dkb 技能按路径引用。"
---

# dkb-shared：共享内核

不是给用户直接调用的技能，而是 `dkb` 共享的契约、模板和脚本。安装时和 `dkb` 一起复制到 `~/.claude/skills/dkb-shared/`。

## 里面有什么

| 路径 | 是什么 |
|---|---|
| `rules/kb-contract.md` | 经验卡契约：四节结构、≤ 20 行、检查点三行、四态、五道闸、三层读取、冷卡与配额 |
| `templates/*.md` | 五类模板：`requirement` / `troubleshooting` / `governance` / `domain` / `testing` |
| `scripts/dkb.py` | 命令行：`new / check / state / search / show / hit / quickref / audit` |

## 怎么被引用

`dkb` 技能里用 `<skills>/dkb-shared/scripts/dkb.py` 调用（`<skills>` = 安装目录，通常是 `~/.claude/skills`）。例如：

```sh
python3 ~/.claude/skills/dkb-shared/scripts/dkb.py search --kb ./kb --query "导出"
python3 ~/.claude/skills/dkb-shared/scripts/dkb.py audit --kb ./kb
```
