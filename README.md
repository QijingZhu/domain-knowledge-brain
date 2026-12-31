# 领域知识大脑 · 让 AI 懂项目的知识底座（公开版）

> 一卡一决策：把「下次别再踩同一个坑」变成可检索、可验证、可淘汰的经验卡。
> 配套设计说明见 [docs/领域知识大脑-设计公开版.md](docs/领域知识大脑-设计公开版.md)。
> 同作者的另一条线（AI 研发交付工作流）：HT 家族 V1 [ht-family-design](https://github.com/QijingZhu/ht-family-design) · V2 [ht-family-design-v2](https://github.com/QijingZhu/ht-family-design-v2)。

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

## 三、功能全景（完整功能地图）

下表把「领域知识大脑」的完整功能逐项列出，并标明公开核心版有没有：

| 功能 | 解决什么问题 | 公开核心版 |
|---|---|---|
| 经验卡四节结构（结论 / 边界 / 核心节 / 检查点三行，正文 ≤ 20 行） | 经验写不成可用的最小决策单元 | ✅ 有 |
| 五类模板（需求分析 / 问题排查 / 技术治理 / 业务沉淀 / 测试经验） | 新卡从模板起手，格式统一 | ✅ 有 |
| 四态流转 candidate → injected → used → effective，`--by` 人工闸门 | 「入库」「被用上」「验证生效」分得清 | ✅ 有 |
| 五道闸（触发 / 准入六问 / 不沉淀清单 / 查重合并 / 配额淘汰） | 库越积越臃肿、垃圾卡混进来 | ◐ 部分：配额、格式可机判；查重合并、六问、不沉淀清单靠人 |
| 配额与体检（总量 50 / 每类 8 / 速查 50 行；冷卡 90 天；过期 180 天） | 库只进不出 | ✅ 有（`audit` 查配额 / 冷卡 / 过期；速查表行数在 `quickref` 生成时检查） |
| 三层读取（速查表 → search top-3 ≤650 字符 → show 全文） | 查到不等于读完，省上下文 | ✅ 有 |
| 命中计数（只用于淘汰与补卡，不当汇报数字） | 不知道哪张卡没人用 | ✅ 有 |
| 五层视图 L1–L5、六条机制、两层资产（团队知识库 + 个人 AI 记忆） | 框架 | 设计稿有，代码无 |
| 无感命中链路：每次提问自动注入相关经验卡（UserPromptSubmit 钩子） | 人忘了搜就等于没卡 | ❌ 完整版有 |
| 三层索引（主索引 → 分类索引 → 卡）+ 三分类知识库（业务知识 / 经验卡 / agent 记忆） | 卡多了找不到 | ❌ 完整版有（本仓单层 kb 目录） |
| 共享记忆体系（多个 AI 入口共用一份记忆，索引 ≤10KB 分层、体检/快照/校验工具） | 每个入口各记各的 | ❌ 完整版有 |
| **自动做梦**（记忆巩固，定时把本机会话里值得记的内容筛成候选记忆） | 会话里说过的好经验没人整理 | ❌ 完整版有，见下 |
| 变更驱动自动校准（代码变了只重核相关段落） | 文档与代码漂移 | ❌ 完整版有 |
| 从合入改动提炼候选卡 / 复盘沉淀 / 全文检索 | 新经验进不来、旧经验搜不到 | ❌ 完整版有 |
| 跨人验证（同事方案实测） | 不知道卡真的好用 | ❌ 仅内部做过校准，不在仓内 |

### 自动做梦（记忆巩固）

「自动做梦」是作者完整版里**个人 AI 记忆层**的一个定时任务：趁夜里把白天 Claude Code 与另一端编程助手的本机会话记录读一遍，筛出「值得长期记住的几条」，经硬校验后追加进记忆目录。叫「做梦」，是因为它做的事像人睡后对白天的记忆做巩固：只留少量、经得起核对的新条目。

| 环节 | 怎么做 |
|---|---|
| 触发 | 每日 03:30 定时跑一次（系统定时器），也可手动跑；同一时刻只允许一个实例（文件锁） |
| 输入 | 两端本机会话转录，**只取用户与助手的正文，不取工具调用轨迹**；按会话游标只读上次之后的新消息（上限 40 个会话 / 每会话 12 条 / 总共 8 万字符）；命中凭据或敏感模式的整条消息在调模型之前就丢弃 |
| 提炼 | 调一次无记忆、只读沙箱的模型会话（临时工作目录，不能改任何文件），只输出候选 JSON：scope / domain / type（只允许 feedback、reference、project）/ title / description / body / sources / evidence / confidence；一轮最多 4 条 |
| 硬校验 | 来源必须属于本批会话；**evidence 必须是原文逐字子串**；confidence ≥ 0.85；长度合规；无敏感内容；同名 / 正文已存在 / 相似度 ≥ 0.6 的近似重复一律拒收。**任一条校验失败 → 整轮不落盘、游标不前进**（下次重读同一批） |
| 写入 | 只**追加新文件**到允许的记忆目录，不改已有正文、不改索引、不改用户画像；写前做私有快照，写完跑一致性校验，失败则恢复并删除新文件 |
| 边界 | 只写记忆条目，不写经验卡、不调用构建知识库的脚本；游标 / 状态 / 报告不进版本库。公开核心版**不含**此功能，需自备模型命令行与定时器 |

它和经验卡库共享同一套设计原则（证据锚点、人工闸门、只追加、可回滚），但面向的是「个人 AI 记忆」而不是团队知识库。

### 参考的 Claude / Anthropic 官方资料

| 资料 | 链接 | 借了什么 |
|---|---|---|
| Claude Code · Memory（CLAUDE.md 与 auto memory） | https://code.claude.com/docs/en/memory | 项目约定分层加载、索引小常驻 + 正文按需读 → 共享记忆「索引 ≤10KB、细则进域文件」 |
| Claude Code · Skills | https://code.claude.com/docs/en/skills | 渐进披露：description 常驻、正文调用时才进上下文 → 速查表常驻、卡片按需读 |
| Claude Code · Hooks | https://code.claude.com/docs/en/hooks | UserPromptSubmit 钩子 → 完整版的「无感命中链路」；「沉默不放行」→ 证据缺失不算通过 |
| Claude Code · Sub-agents | https://code.claude.com/docs/en/sub-agents | 独立上下文子会话执行「做梦」提炼，脚本负责落盘与校验 |
| Claude Code · Best practices | https://code.claude.com/docs/en/best-practices | fresh context、项目约定常驻 |
| Building Effective Agents | https://www.anthropic.com/engineering/building-effective-agents | workflow 与 agent 二分：检索、体检、做梦（定时编排 + 一次性调用）属于 workflow |
| Agent Skills 开放标准 | https://agentskills.io | 技能目录与渐进披露规范 |
| Model Context Protocol | https://modelcontextprotocol.io | 外部能力接入端口 |

说明：其中 CLAUDE.md 三层加载在作者内部设计稿里被明文引用过，其余为事后对标核对的出处；表中写明每条借了什么。完整版的「自动做梦」「无感命中」等不在本仓代码里。

> 配额口径：本仓沿用 50 / 8 / 50；作者内部上线后已调整为取消总量上限、速查表 ≤60 行（见设计稿 §10）。

---

## 四、一键安装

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

## 五、怎么用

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

## 六、跑自测

```sh
python3 -m unittest discover -s tests -v
```

覆盖：建卡与校验、格式反例（缺章节 / 超行数 / 检查点不是三行）、四态流转与拒绝、检索只命中已生效卡、命中计数、速查表、体检（冷卡 / 过期 / 配额）。

---

## 七、边界（它不做什么）

- **不做向量检索**：库 ≤ 500 条时关键词 + 速查表更准、更便宜、可解释；超过再评估。
- **不自动入库**：自动只能提议，`→ injected` 必须有人 `--by` 确认。
- **不做 push 型 wiki**：不是「大家来写文档的地方」，是一卡一决策的最小知识单元。
- **量化收益没做对照**：设计稿只列规模与过程数字，不报百分比。
- **语义对不上的同义词搜不到**：关键词匹配的固有局限。

---

## 许可

MIT License，见 [LICENSE](LICENSE)。
