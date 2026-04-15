<div align="center">

# 🧠 Knowledge System Evo

**An AI-powered compound knowledge system — where every processing step is not an end, but the input for the next.**

[![Myco v0.4.1](https://img.shields.io/badge/Myco-v0.4.1-7c3aed)](https://github.com/Battam1111/Knowledge-system-evo)
[![Python >=3.10](https://img.shields.io/badge/Python-%3E%3D3.10-3776AB?logo=python)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](Myco/LICENSE)
[![MCP Protocol](https://img.shields.io/badge/MCP-Protocol-00d4aa)](https://modelcontextprotocol.io)
[![Obsidian](https://img.shields.io/badge/Obsidian-Vault-8b5cf6?logo=obsidian)](https://obsidian.md)

English · [中文](README.md)

</div>

---

## 📖 What Is This?

Knowledge System Evo is an AI-driven knowledge management system built on the **Myco Cognitive Substrate Framework**. It combines AI Agent cognitive capabilities with structured knowledge management, implementing a closed-loop workflow of **continuous ingestion, digestion, output, and inspection**.

The core philosophy comes from **Compound Engineering**:

> ❌ Don't just let AI generate one-time results.
> ✅ Let AI help you build a system that continuously improves and self-enhances.

### 🌐 Dual-Layer Architecture

This repository contains two tightly integrated components:

| Component | Description |
|-----------|-------------|
| **Myco** | Agent-First Symbiotic Cognitive Substrate — provides AI Agents with metabolic pipelines, immune systems, and mycelial networks |
| **Knowledge System** | A Myco substrate instance — a compound knowledge system based on Zettelkasten note-taking, with Obsidian as the presentation layer |

```
┌─────────────────────────────────────────────────┐
│           Knowledge System (Substrate Instance)   │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐         │
│  │  Obsidian │  │  Trae   │  │Claude   │         │
│  │ (Display) │  │ (Action)│  │ Code    │         │
│  └────┬─────┘  └────┬────┘  └────┬────┘         │
│       └──────────────┼───────────┘               │
│                      │ MCP                       │
│  ┌───────────────────┴───────────────────┐       │
│  │       Myco Cognitive Substrate (v0.4.1) │     │
│  │  Ingestion → Digestion → Circulation   │     │
│  │       → Homeostasis → Genesis           │     │
│  └───────────────────────────────────────┘       │
└─────────────────────────────────────────────────┘
```

---

## ✨ Key Features

### 🔄 Four-Step Closed Loop

```
┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
│  📥 Ingest│ ──▶ │ 🔬 Digest│ ──▶ │ 📤 Output│ ──▶ │ 🔍Inspect│
└──────────┘     └──────────┘     └──────────┘     └──────────┘
      │                │                │                │
      ▼                ▼                ▼                ▼
   raw/           knowledge/        outputs/        inspection/
(raw material)  (knowledge)      (content)      (audit reports)
```

| Step | Action | Description | Output |
|:----:|--------|-------------|--------|
| 📥 **Ingest** | Standardize | Convert external inputs (web/papers/podcasts/PDFs) to Markdown | `raw/YYYY/MM/` |
| 🔬 **Digest** | Compile | Compile raw materials into reusable knowledge structures | Summaries / Concept Cards / Topic Pages |
| 📤 **Output** | Contextualize | Answer questions or generate content based on the knowledge system | Q&A / Articles / Memos |
| 🔍 **Inspect** | Audit | Periodically check structural issues and generate reports | Inspection Reports |

### 🍄 Myco's Five Biological Pillars

| Subsystem | Biological Role | Responsibility |
|-----------|----------------|----------------|
| **Genesis** | Spawning | Bootstrap a new substrate skeleton |
| **Ingestion** | Feeding | Unfiltered ingestion of raw inputs |
| **Digestion** | Metabolism | Drive eternal iteration and evolution |
| **Circulation** | Perfusion | Maintain mycelial graph connectivity |
| **Homeostasis** | Immunity | Enforce invariants and quality checks |

### 🛡️ 8-Dimension Immune System

| ID | Category | Name | Function |
|----|----------|------|----------|
| M1 | Structural | CanonIdentityFields | Check canon identity fields |
| M2 | Structural | EntryPointExists | Check entry point exists |
| M3 | Structural | WriteSurfaceDeclared | Check write surface declared |
| SH1 | Shipped | PackageVersionRef | Check version reference resolvable |
| MB1 | Metabolic | RawNotesBacklog | Check raw notes backlog |
| MB2 | Metabolic | NoIntegratedYet | Check no integrated notes yet |
| SE1 | Semantic | DanglingRefs | Check dangling references |
| SE2 | Semantic | OrphanIntegrated | Check orphan integrated notes |

---

## 🚀 Quick Start

### Prerequisites

- **Python** >= 3.10
- **Obsidian** (optional, for browsing the knowledge graph)
- **Claude Code / Trae** (optional, for AI Agent operations)

### Install Myco

```bash
# Basic installation
pip install myco

# With MCP support (recommended)
pip install 'myco[mcp]'

# Development installation
pip install -e ".[dev,mcp]"
```

### One-Click Install to AI Coding Tools

```bash
# Claude Code
myco-install claude-code

# Cursor
myco-install cursor

# VS Code
myco-install vscode

# Windsurf
myco-install windsurf

# Zed
myco-install zed

# Claude Desktop
myco-install claude-desktop

# OpenClaw
myco-install openclaw
```

### Initialize the Knowledge System

```bash
# Bootstrap a new substrate (one-time)
myco genesis --project-dir ./my-knowledge --substrate-id my-knowledge

# Import seed knowledge packs (optional)
myco seed --auto-detect

# Run the interactive tutorial
myco tour
```

### Run the Minimal Loop

```bash
# 1. Session start — sense substrate state
myco hunger --execute

# 2. Capture knowledge
myco eat "Found a performance issue: DB queries not using indexes" --tags "performance,db"

# 3. Digest knowledge
myco reflect

# 4. Check health
myco health

# 5. Session end
myco session-end
```

---

## 🛠️ Usage

### Method 1: Obsidian Browser (Daily Browsing)

1. Open `knowledge-system/` folder in Obsidian
2. Browse `raw/`, `knowledge/`, `outputs/` via the file explorer
3. Navigate between knowledge entries using `[[wikilinks]]`
4. Use the backlinks panel to view reference relationships
5. Use Templater plugin + templates in `.obsidian/templates/` for quick file creation

### Method 2: AI Agent Operations (Batch Processing)

Tell the AI to read `AGENTS.md` first, then use standard instruction templates:

```
# Ingest
Please read AGENTS.md first, then follow prompts/ingest.md to ingest the following content as a standardized raw file

# Digest
Please read AGENTS.md first, then follow prompts/digest.md to digest the following raw files

# Output
Please read AGENTS.md first, then follow prompts/output.md to answer the following question based on the knowledge system

# Inspect
Please read AGENTS.md first, then follow prompts/inspect.md to perform an inspection of the knowledge system
```

### Method 3: Claude Code Integration (Automated Runtime)

Claude Code achieves automation through:

- **MCP Server**: Via `.mcp.json` config, the Agent can directly call all Myco commands
- **Hooks**: `SessionStart` auto-executes `hunger`, `PreCompact` auto-executes `session-end`
- **Skills**: `hunger` and `session-end` skills provide session rituals

### Method 4: Trae IDE Integration

Import the 4 skill packs from `.trae/skills/` in Trae IDE:

| Skill | Trigger Words |
|-------|--------------|
| `knowledge-ingest` | "ingest", "save", "store" |
| `knowledge-digest` | "digest", "compile", "refine" |
| `knowledge-output` | "answer", "generate", "write" |
| `knowledge-inspect` | "inspect", "check", "audit" |

### Method 5: Python CLI Tools

```bash
# Check Obsidian connection
python tools/ks.py health

# Search knowledge base
python tools/ks.py search "keyword"

# Ingest new material
python tools/ks.py ingest --title "Title" --content "Content" --source-url "https://..."

# Open file in Obsidian
python tools/ks.py open knowledge/index/index.md

# View master index
python tools/ks.py index
```

---

## 📁 Project Structure

```
Knowledge-system-evo/
├── Myco/                          # 🍄 Myco Cognitive Substrate Framework
│   ├── src/myco/                  #    Framework source code
│   │   ├── core/                  #      Core modules (canon, context, paths, version)
│   │   ├── surface/               #      Surface layer (CLI + MCP)
│   │   ├── ingestion/             #      Ingestion (eat, hunger, sense, forage, seed, tour)
│   │   ├── digestion/             #      Digestion (reflect, digest, distill, output)
│   │   ├── circulation/           #      Circulation (perfuse, propagate)
│   │   ├── homeostasis/           #      Homeostasis (immune, health, inspect)
│   │   ├── genesis/               #      Genesis (genesis)
│   │   └── seed_packs/            #      Seed packs (python-web, react, data-science, devops)
│   ├── tests/                     #    Test suite
│   ├── docs/                      #    Architecture docs (L0-L3)
│   ├── pyproject.toml             #    Project configuration
│   └── LICENSE                    #    MIT License
│
├── knowledge-system/              # 🧠 Knowledge System (Myco Substrate Instance)
│   ├── raw/                       #    📥 Ingestion layer: raw material pool
│   ├── knowledge/                 #    🔬 Knowledge layer (Zettelkasten)
│   │   ├── fleeting/              #      💭 Fleeting thoughts
│   │   ├── literature/            #      📚 Reading notes & summaries
│   │   ├── permanent/
│   │   │   ├── concepts/          #      💎 Concept cards (atomic)
│   │   │   └── topics/            #      🗺️ Topic pages (comprehensive)
│   │   └── index/                 #      📋 Index & navigation
│   ├── outputs/                   #    📤 Output layer
│   │   ├── qa/                    #      ❓ Q&A archive
│   │   ├── article/               #      ✍️ Articles
│   │   ├── memo/                  #      📝 Research memos
│   │   └── social/                #      📢 Social media
│   ├── inspection/                #    🔍 Inspection reports
│   ├── tools/                     #    🛠️ Python CLI tools (12 modules)
│   ├── prompts/                   #    📋 AI prompt templates
│   ├── schemas/                   #    📐 Schema templates
│   ├── skills/                    #    Claude Code skill packs
│   ├── .trae/skills/              #    Trae IDE skill packs
│   ├── .obsidian/                 #    Obsidian Vault config
│   ├── .github/workflows/         #    CI/CD config
│   └── docs/                      #    Myco architecture docs
│
├── README.md                      # Chinese README
└── README_en.md                   # This file (English)
```

---

## 🎮 Myco Command Reference (17 Verbs)

| Command | Subsystem | MCP Tool | Description |
|---------|-----------|----------|-------------|
| `genesis` | Genesis | `myco_genesis` | Bootstrap a new substrate |
| `hunger` | Ingestion | `myco_hunger` | Report substrate hunger state |
| `eat` | Ingestion | `myco_eat` | Capture a raw note |
| `sense` | Ingestion | `myco_sense` | Search substrate by keyword |
| `forage` | Ingestion | `myco_forage` | List ingestible files |
| `seed` | Ingestion | `myco_seed` | Import seed knowledge packs |
| `tour` | Ingestion | `myco_tour` | Interactive getting-started tutorial |
| `reflect` | Digestion | `myco_reflect` | Batch-promote raw notes |
| `digest` | Digestion | `myco_digest` | Promote a single note |
| `distill` | Digestion | `myco_distill` | Create a distillation proposal |
| `output` | Digestion | `myco_output` | Export refined knowledge |
| `perfuse` | Circulation | `myco_perfuse` | Report cross-reference graph health |
| `propagate` | Circulation | `myco_propagate` | Publish to downstream substrates |
| `immune` | Homeostasis | `myco_immune` | Run immune lint |
| `health` | Homeostasis | `myco_health` | Knowledge health dashboard |
| `inspect` | Homeostasis | `myco_inspect` | Full substrate inspection |
| `session-end` | Meta | `myco_session_end` | reflect + immune --fix |

**Global flags**: `--project-dir` (override substrate path), `--json` (JSON output), `--exit-on` (exit policy)

---

## 🏛️ Myco Architecture Layers

```
L0  Vision        Five Root Principles (Only For Agent, Eternal Ingestion, Eternal Evolution, Eternal Iteration, Universal Interconnection)
L1  Contract      Seven Hard Rules (R1-R7: Session rituals, sense-before-assert, instant capture, cross-reference, etc.)
L2  Doctrine      Five Subsystem Doctrines (Genesis, Ingestion, Digestion, Circulation, Homeostasis)
L3  Implementation Package mapping, command manifest, migration strategy
L4  Live Substrate _canon.yaml + code + notes/
```

> **Strict rule**: L0 > L1 > L2 > L3 > L4 — lower layers must obey upper layers.

---

## 🧩 Built-in Seed Knowledge Packs

| Pack | Contents | Files |
|------|----------|-------|
| `python-web` | FastAPI, project structure, testing, database, deployment | 5 |
| `react` | Component basics, state management, performance | 3 |
| `data-science` | Pandas, data visualization | 2 |
| `devops` | Docker, CI/CD | 2 |

```bash
# List available packs
myco seed --list

# Auto-detect project type and recommend
myco seed --auto-detect

# Import a specific pack
myco seed --pack python-web
```

---

## 🔌 MCP Integration

Myco integrates with AI coding tools via MCP (Model Context Protocol). Every CLI command maps to an MCP tool:

```json
{
  "mcpServers": {
    "myco": {
      "command": "mcp-server-myco",
      "args": []
    }
  }
}
```

All MCP tool responses include a `substrate_pulse` sidebar reminding the Agent to follow R1-R7 rules.

Supports stdio / SSE / Streamable HTTP transports.

---

## 🌱 Inspiration

### Andrej Karpathy — LLM Knowledge Bases

Karpathy shared his complete workflow for building personal knowledge bases with LLMs on [X/Twitter](https://x.com/karpathy/status/2039805659525644595) (19M+ views):

> Use LLMs to "compile" raw data into .md wikis, then use CLI tools for Q&A and incremental enhancement, all viewed in Obsidian.

### Samuel — Compound Engineering

Samuel systematically proposed the **Compound Engineering** methodology:

> Don't just let AI generate one-time results. Let AI help you build a system that continuously improves and self-enhances.

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](Myco/CONTRIBUTING.md) for details.

```bash
# Development setup
git clone https://github.com/Battam1111/Knowledge-system-evo.git
cd Knowledge-system-evo/Myco
pip install -e ".[dev,mcp]"

# Run tests
pytest tests/ -q

# Run immune system
myco immune
```

---

## 📄 License

This project is licensed under the [MIT License](Myco/LICENSE).

---

<div align="center">

**Every processing step is not an end, but the input for the next.**

</div>
