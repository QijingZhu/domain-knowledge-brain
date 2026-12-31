---
name: "dkb"
description: "领域知识大脑入口：用经验卡管「下次别再踩同一个坑」。写方案/改代码前检索已生效的经验卡（三层读取、top-3 摘要）；被纠正、返工、新发现时按五道闸建候选卡（candidate），人工确认后转 injected；定期体检（冷卡 / 过期 / 超配额）。当用户输入 /dkb，或要求查经验 / 沉淀经验 / 整理经验卡 / 检查知识库时使用。"
---

# dkb：领域知识大脑（经验卡）

一卡一决策：**结论 → 边界 → 核心节 → 检查点**（≤ 20 行，检查点正好三行）。

知识库就是一个目录 `<kb>`：

```
<kb>/
  QUICKREF.md                 # 速查表（自动生成，一卡一行）
  cards/<type>/<id>.md        # 经验卡（每张一个 md 文件）
```

工具在 `<skills>/dkb-shared/scripts/dkb.py`（`<skills>` = 本技能所在目录的上一级，通常 `~/.claude/skills`）；契约见 `../dkb-shared/rules/kb-contract.md`，五类模板在 `../dkb-shared/templates/`。

下文的 `DKB` 都指 `python3 <skills>/dkb-shared/scripts/dkb.py`。

## 什么时候用

- **写方案 / 改代码前**：先 `search` 一把，看有没有踩过的坑。
- **被纠正 / 返工 / 新发现 / 同名问题第二次出现**：评估要不要建卡。
- **定期**：`audit` 体检，处理冷卡、过期卡、超配额。
- 用户说 `/dkb` 或「查一下经验卡 / 沉淀一条经验 / 整理知识库」。

## 流程一：检索（写方案前）

```sh
python3 <skills>/dkb-shared/scripts/dkb.py search --kb <kb> --query "导出 JSON 验收"
```

- 只返回已生效（injected / used / effective）的卡，top-3 摘要、总长 ≤ 650 字符。
- 命中后要看全文：`dkb.py show --kb <kb> --id KB-0001`。
- 命中的卡要**把它的检查点写进方案约束**，并在方案里引用编号；到验收阶段逐条核对是否执行过。
- 用上了就记一次：`dkb.py hit --kb <kb> --id KB-0001`。
- 想扫全库：读 `<kb>/QUICKREF.md`（或 `dkb.py quickref --kb <kb>` 刷新它）。

## 流程二：沉淀（建卡 / 更新卡）

先过五道闸（`../dkb-shared/rules/kb-contract.md` §三）：

1. **触发**：是不是被纠正 / 返工 / 新发现 / 同名问题第二次出现？不是就先别建。
2. **查重**：`search` / `quickref` 看已有卡能不能覆盖——能覆盖就**更新原卡**（改 `verified` 日期），不新建。
3. **准入六问**：够不够通用？有没有证据？已有卡能不能覆盖？是不是只对一个人成立？下个月还成立吗？能不能写出可核对的判据？
4. **不沉淀**：一次性信息、临时状态、没验证的猜测——不建卡。

建卡：

```sh
python3 <skills>/dkb-shared/scripts/dkb.py new --kb <kb> --type requirement \
  --title "导出功能的验收标准要可解析" --triggers "导出,JSON,验收"
```

- 模板会生成一张 `candidate` 卡；把占位文字改成真内容（结论 / 边界 / 核心节 / 检查点，正文 ≤ 20 行）。
- 校验：`dkb.py check --kb <kb>`（四节齐全、≤ 20 行、检查点三行、日期、id 唯一）。
- **人工确认后**才转 `injected`：

```sh
python3 <skills>/dkb-shared/scripts/dkb.py state --kb <kb> --id KB-0001 --to injected --by <确认人>
python3 <skills>/dkb-shared/scripts/dkb.py quickref --kb <kb>
```

- 后续：方案引用了 → `--to used`；验收确认生效 → `--to effective`。只能一步步往前。

## 流程三：体检

```sh
python3 <skills>/dkb-shared/scripts/dkb.py audit --kb <kb>
```

- 报告：格式不合规、配额（全局 ≤ 50 / 每类 ≤ 8 / 速查 ≤ 50 行）、冷卡（90 天零命中）、过期（`verified` 超过 180 天）。
- 冷卡：场景消失了就淘汰，索引没挂上就补 `triggers`。
- 有告警时退出码是 1。

## 红线

- **默认不建卡**：宁缺毋滥；已有卡能覆盖就更新原卡。
- **不跳过人工闸门**：`candidate` 不能被检索命中，也不能自己转 `injected`——必须有人 `--by`。
- **不编判据**：「判据」必须可核对（可 grep 的词 / 可执行的命令 / 断言），不能写「注意质量」这种空话。
- **不把没核对的当真**：结论要带证据锚点（`文件:行号` / `文件#章节` / 命令输出）。
- **命中计数只用于淘汰与补卡**，不要拿它当汇报数字。
