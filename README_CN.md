# Mini Paper Agent

从零构建的论文阅读 AI Agent（不依赖 LangChain）。灵感来源于 [Claude Code 教学实现](https://github.com/anthropics/claude-code)，可以搜索 arXiv、下载论文、读取特定章节、对比论文、总结研究发现。

## 架构总览

```
mini_paper_agent/
├── main.py                    # CLI 入口 — 组装所有组件
│
├── core/                      # Agent 基础设施（框架无关）
│   ├── agent.py               # PaperAgent: 主循环 while stop_reason=="tool_use"
│   ├── sub_agent.py           # SubAgent: WORK→IDLE→SHUTDOWN 生命周期，后台线程
│   ├── tool.py                # Tool 抽象基类 + ToolSpec 数据类
│   ├── tool_registry.py       # ToolRegistry: 注册、生成 LLM schema、分发执行
│   ├── skill.py               # SkillManager: 两层技能加载（目录 + 按需）
│   ├── message_bus.py         # MessageBus: 基于 JSONL 的多 agent 通信
│   └── prompt.py              # PromptBuilder: 根据上下文拼接系统提示词
│
├── paper/                     # 论文领域逻辑
│   ├── models.py              # Paper 数据类 (arxiv_id, title, authors, ...)
│   ├── index.py               # PaperIndex: 持久化本地元数据缓存 (JSON)
│   ├── arxiv_client.py        # arXiv API 封装 (搜索、按ID获取)
│   └── pdf_reader.py          # PDF 下载 + 文本提取 + 章节切分
│
├── tools/                     # 工具实现（每个工具一个类）
│   ├── search_tools.py        # search_arxiv, search_index
│   ├── paper_tools.py         # download_paper, read_paper, list_papers
│   ├── analysis_tools.py      # compare_papers
│   ├── skill_tools.py         # load_skill, list_skills
│   └── system_tools.py        # task (生成子 agent), todo_write
│
├── skills/                    # 领域知识（按需加载）
│   ├── paper-reading/SKILL.md
│   ├── llm-reasoning/SKILL.md
│   └── nlp-foundations/SKILL.md
│
└── storage/                   # 持久化状态
    ├── paper_index.json       # 论文元数据索引
    └── .mailboxes/            # MessageBus 邮箱文件
```

## 核心概念

### Agent 循环

主 agent 运行一个 `while` 循环（对标教学实现的 s01/s02）：

```
用户输入 → Agent Loop:
  1. 检查 MessageBus 收件箱（子 agent 结果）
  2. 构建系统提示词（注入技能目录 & 已加载技能）
  3. 调用 LLM（携带工具定义）
  4. 如果 stop_reason != "tool_use" → 返回最终答案
  5. 执行工具调用 → 追加 tool_result → 重复
```

### 工具系统

每个工具继承 `Tool(ABC)`，需要实现：
- `spec` — LLM 函数定义（名称、描述、JSON Schema、分类）
- `execute(**kwargs) → str` — 实际执行逻辑

工具注册到 `ToolRegistry`，它负责生成 LLM 的 function schema 和按名分发。

| 工具名 | 分类 | 功能 |
|--------|------|------|
| `search_arxiv` | search | 搜索 arXiv，自动加入 PaperIndex |
| `search_index` | search | 搜索本地论文缓存 |
| `download_paper` | paper | 下载 PDF + 提取文本 |
| `read_paper` | paper | 读取论文特定章节 |
| `list_papers` | paper | 列出已索引/已下载论文 |
| `compare_papers` | analysis | 下载并对比两篇论文 |
| `load_skill` | system | 加载技能完整内容 |
| `list_skills` | system | 列出可用技能 |
| `task` | system | 生成子 agent 处理子任务 |
| `todo_write` | system | 追踪任务进度 |

### SubAgent（子代理）

子代理在后台线程中运行，拥有受限的工具集（对标 s06/s15/s17）：

```
生命周期: WORK → (tool_use? 继续) → (stop? → IDLE) → (timeout? → SHUTDOWN)
```

- **Researcher**: 搜索 + 论文工具（可以再 spawn 子 agent）
- **Analyst**: 论文 + 分析工具（禁止搜索、禁止 spawn — 防止无限递归）
- 结果通过 MessageBus 的 `"result"` 类型消息返回
- 只返回最终摘要，子 agent 的完整历史会被丢弃

### 技能系统

两层加载设计（对标 s07）：

- **第一层（低开销）**：系统提示词中注入技能名称 + 一行描述（~50 token/个）
- **第二层（按需）**：通过 `load_skill` 工具加载完整 SKILL.md（~2000 token/个）

### 通信机制

SubAgent 与主 Agent 之间通过 `MessageBus` 通信（对标 s15/s16）：
- 每个 agent 一个 `{name}.jsonl` 收件箱文件
- 消息以 JSON 行追加写入（原子操作）
- `read_inbox()` 是破坏性读取（返回全部消息后删除文件）
- 消息类型: `message`、`result`、`shutdown_request`、`shutdown_response`

### 编排示例

**场景：帮我总结最近 3 篇 LLM 推理论文**

```
Turn 1: search_arxiv("LLM reasoning", max_results=5)
Turn 2: load_skill("llm-reasoning")  # 加载领域知识
Turn 3: task("Summarize papers [ids...]", role="analyst")
         └── SubAgent: download → read → summarize → send result via MessageBus
Turn 4: 收件箱注入 → LLM 格式化最终回答
```

**场景：对比论文 A 和 B**

```
Turn 1: search_index("2301.12345")  # 检查是否已索引
Turn 2: compare_papers(paper_a, paper_b, aspect="methodology")
         └── 确保都已下载 → 并排返回文本
Turn 3: LLM 分析差异 → 输出结构化对比
```

## 环境配置

### 1. 创建 conda 环境

```bash
conda create -n mini_paper_agent python=3.12 -y
conda activate mini_paper_agent
pip install anthropic arxiv pypdf2 pyyaml python-dotenv
```

### 2. 设置环境变量

```bash
export ANTHROPIC_API_KEY="your-api-key"
export ANTHROPIC_MODEL="claude-sonnet-4-6"      # 可选
export ANTHROPIC_BASE_URL="..."                  # 可选，用于自定义端点
```

也可将 `.env.example` 复制为 `.env` 并填入 key（环境变量优先）。

### 3. 启动

```bash
python main.py
```

## 使用示例

```
>> 帮我找 3 篇关于 LLM 推理的最新论文
>> 总结这几篇论文的方法论
>> 对比论文 2301.12345 和 2302.67890 的方法部分
>> 解释论文 2301.12345 的技术方案
```

## 设计原则

- **零框架依赖**：只用 `anthropic` SDK 调 LLM 和 `arxiv` 搜论文
- **面向对象**：每个组件是一个类，各自独立文件 — 不做大杂烩
- **高扩展性**：新工具只需继承 `Tool` 并注册，无需改动其他代码
- **角色隔离**：每个 subagent 角色拿到的是过滤后的工具集，防止越权操作
