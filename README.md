# 领域知识大脑 · 让 AI 懂项目的知识底座（公开版）

> 一卡一决策：把「下次别再踩同一个坑」变成可检索、可验证、可淘汰的经验卡。
> 配套设计说明见 [docs/领域知识大脑-设计公开版.md](docs/领域知识大脑-设计公开版.md)。

---

## 一、它解决什么问题

知识从来不缺存放的地方，缺的是「在需要的时候、以正确形态、被用上」。经验卡在解决这四件事：

| 问题 | 常见表现 | 领域知识大脑怎么处理 |
|---|---|---|
| **经验留不住** | 踩过的坑只在个别人脑子里；AI 每开一个新会话就失忆 | 经验卡：一卡一决策，**结论 / 边界 / 核心节 / 检查点**四节，正文 ≤ 20 行，落盘成 Markdown |
| **知识库必然腐烂** | wiki 靠自觉写、自觉更新，最后没人看 | 写入挂在既有动作上；每条结论带**证据锚点**和**核对日期**（不看文件修改时间）；90 天零命中进冷卡评估 |
| **查到不等于用上** | 搜到了、看一眼、还是照旧做 | **检查点三行**（阶段 / 动作 / 判据）；四态 `candidate → injected → used → effective`，只有走到 `effective` 才算被用上 |
| **越积越臃肿** | 只进不出，库越来越大、越来越没人信 | **默认不建卡** + 五道闸（触发 / 准入六问 / 不沉淀清单 / 查重合并 / 配额淘汰）；配额写死：全局 ≤ 50、每类 ≤ 8、速查 ≤ 50 行 |

一句话：**它不试图把文档喂给 AI，而是把「该记住的那一条」做成可检索、可核对、会过期的卡片。**

---

## 二、里面有什么

| 路径 | 是什么 |
|---|---|
| `docs/领域知识大脑-设计公开版.md` | 设计说明：为什么这么设计、业界对标、反向取舍、诚实口径 |
| `skills/dkb/` | 入口技能：检索（写方案前）、沉淀（建卡 / 更新卡）、体检（冷卡 / 过期 / 配额） |
| `skills/dkb-shared/rules/kb-contract.md` | 卡片契约：四节结构、≤ 20 行、检查点三行、四态、五道闸、三层读取 |
| `skills/dkb-shared/templates/` | 五类模板：需求分析 / 问题排查 / 技术治理 / 业务沉淀 / 测试经验 |
| `skills/dkb-shared/scripts/dkb.py` | 命令行：`new / check / state / search / show / hit / quickref / audit` |
| `tests/` | 命令行自测（unittest） |
| `install.sh` | 一键安装 / 卸载 |

> 这是**公开核心版**：把设计稿里可独立运行的部分抽出来——卡片契约 + 五类模板 + 建卡/校验/流转/检索/命中/体检脚本。
> 完整版里依赖内部系统的能力（内部记忆层、自动校准流水线、团队知识库同步等）不随本仓分发。
> 与设计稿的口径差异：设计稿 §6 说「目前只有 candidate 全量落地」是作者内部上线时的状况；本仓的 `dkb.py` 已把四态流转（含 `--by` 人工闸门）实现出来。

---

## 三、一键安装

要求：有 `python3`（3.8+）。技能装到 Claude Code 的 skills 目录（默认 `~/.claude/skills`）。

```sh
git clone https://github.com/QijingZhu/domain-knowledge-brain.git
cd domain-knowledge-brain
./install.sh
```

装完会提示 2 个目录已就位（技能 `dkb` + 共享内核 `dkb-shared`），重启会话即可在 Claude Code 里用（输入 `/dkb`）。

其他用法：

```sh
./install.sh --dir <你的 skills 目录>   # 装到指定目录（如项目里的 .claude/skills）
./install.sh --uninstall                 # 卸载（只删本仓装进去的目录）
./install.sh --dry-run                   # 只打印会做什么，不写盘
```

安装是幂等的：重复跑只会覆盖本仓的技能目录，不碰其他技能。如果目标目录里已有同名目录但不是本仓装的，会先备份成 `<名字>.bak-<时间戳>` 再装，不直接覆盖。

---

## 四、怎么用

知识库就是一个普通目录（下称 `<kb>`），你可以在任何项目里建一个，比如 `./kb`：

```
<kb>/
  QUICKREF.md                 # 速查表（自动生成，一卡一行）
  cards/<type>/<id>.md        # 经验卡，一卡一个 Markdown 文件
```

### 方式 1：在已安装的会话里用 `/dkb`

```
/dkb 写导出功能之前，先查一下有没有踩过的坑
```

它会按 `dkb` 技能：先 `search` 命中已生效的卡（只给 top-3 摘要，要看全文再 `show`）；命中后把卡的**检查点**写进方案约束，并在验收阶段逐条核对。被纠正 / 返工 / 新发现时，按五道闸评估要不要建卡。

### 方式 2：手动命令行

```sh
SKILLS=~/.claude/skills
DKB="python3 $SKILLS/dkb-shared/scripts/dkb.py"
KB=./kb

# 1) 建候选卡（从模板生成，status=candidate）
$DKB new --kb $KB --type troubleshooting --title "导出空文件要先判空" --triggers "导出,空文件"

# 2) 改好占位文字后校验格式（四节 / ≤20 行 / 检查点三行 / id 唯一）
$DKB check --kb $KB

# 3) 人工确认后转 injected（--by 必填，这是人工闸门），再刷新速查表
$DKB state --kb $KB --id KB-0001 --to injected --by 张三
$DKB quickref --kb $KB

# 4) 写方案前检索（只搜得到 injected 及之后的卡，top-3 摘要、总长 ≤650 字符）
$DKB search --kb $KB --query "导出 空文件"
$DKB show --kb $KB --id KB-0001          # 看全文
$DKB hit --kb $KB --id KB-0001           # 记一次命中

# 5) 方案引用了 → used；验收确认生效 → effective（只能一步步往前）
$DKB state --kb $KB --id KB-0001 --to used
$DKB state --kb $KB --id KB-0001 --to effective

# 6) 体检：格式 / 配额 / 冷卡（90 天零命中） / 过期（核对日期超 180 天）
$DKB audit --kb $KB
```

| 命令 | 作用 |
|---|---|
| `new --type --title --triggers` | 从模板建一张候选卡（`candidate`） |
| `check [--id]` | 校验格式，不合规退出码 1 |
| `state --id --to --by` | 四态流转，只能向前走一步；转 `injected` 必须带 `--by` |
| `search --query [--top 3]` | 关键词检索已生效的卡，只回摘要 |
| `show --id` | 看一张卡的全文 |
| `hit --id` | 命中计数 +1（只用于淘汰与补卡，不做汇报数字） |
| `quickref` | 生成速查表 `QUICKREF.md` |
| `audit [--stale-days 180]` | 体检，有告警退出码 1 |

---

## 五、跑自测

```sh
python3 -m unittest discover -s tests -v
```

覆盖：建卡与校验、格式反例（缺章节 / 超行数 / 检查点不是三行）、四态流转与拒绝、检索只命中已生效卡、命中计数、速查表、体检（冷卡 / 过期 / 配额）。

---

## 六、边界（它不做什么）

- **不做向量检索**：库 ≤ 500 条时关键词 + 速查表更准、更便宜、可解释；超过再评估。
- **不自动入库**：自动只能提议，`→ injected` 必须有人 `--by` 确认。
- **不做 push 型 wiki**：不是「大家来写文档的地方」，是一卡一决策的最小知识单元。
- **量化收益没做对照**：设计稿只列规模与过程数字，不报百分比。
- **语义对不上的同义词搜不到**：关键词匹配的固有局限。

---

## 许可

MIT License，见 [LICENSE](LICENSE)。
