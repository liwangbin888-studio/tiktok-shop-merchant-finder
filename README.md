# tiktok-shop-merchant-finder

An open-source AI Agent Skill that reads shop names from a **Feishu / Lark Spreadsheet**, looks up **publicly listed merchant contact information** (phone number, email, business address) on **official TikTok Shop**, classifies outreach priority (`A级 / B级 / C级`), and prepares clean text-formatted cells to write back to Feishu.

一个开源的 AI Agent Skill：读取 **飞书电子表格** 中的店铺名称（及可选的商品链接），前往 **TikTok Shop 官网** 提取商家**公开**展示的联系方式（电话号码、邮箱、公司地址），自动完成号码格式清洗与建联分级（`A级 / B级 / C级`），并生成可直接回填飞书的纯文本单元格数据。

> [!IMPORTANT]
> **Compliance & Privacy Notice / 合规与隐私声明**
> - This skill extracts **only publicly displayed** merchant information from official TikTok Shop pages (`About this shop -> Business / Seller information`).
> - It does **not** bypass logins, paywalls, anti-bot gates, or CAPTCHAs.
> - All example files in `examples/` use **100% fictional** data. Never commit real merchant contact details, internal Feishu URLs/tokens, or customer data to public repositories.

## Workflow / 工作流

```mermaid
flowchart LR
    A["Feishu Sheet\n(店铺名称 / 可选产品链接)"] --> B["Read & Deduplicate\n(lark-cli +csv-get)"]
    B --> C["TikTok Shop Official\n(关于此店铺 → 商家信息)"]
    C --> D["Normalize & Triage\n(prepare_feishu_contacts.py)"]
    D --> E["Local Full CSV Archive\n(含电话/邮箱/地址/店铺页)"]
    D --> F["Feishu Write-Back\n(number_format: '@')"]
```

## Directory Structure / 目录结构

```text
tiktok-shop-merchant-finder/
├── SKILL.md                               # Skill entrypoint (YAML frontmatter + 4-step runbook)
├── references/
│   └── tiktok-feishu-runbook.md           # DOM lookup paths, A/B/C tiering, lark-cli pitfalls
├── scripts/
│   └── prepare_feishu_contacts.py         # Zero-dependency Python 3 normalizer & Feishu payload builder
├── examples/
│   ├── sample_input.csv                   # Fictional Feishu rows
│   └── sample_scraped.json                # Fictional TikTok Shop contact results
├── LICENSE                                # MIT
└── README.md
```

## Installation / 安装方式

### Antigravity / Codex / Claude Code
Copy this folder into your skills root directory:

```bash
# Global (all workspaces)
cp -r tiktok-shop-merchant-finder ~/.agents/skills/tiktok-shop-merchant-finder

# Or workspace-level
cp -r tiktok-shop-merchant-finder <your-project>/.agents/skills/tiktok-shop-merchant-finder
```

### Prerequisites / 前置依赖
- **Python 3.9+** (standard library only — zero `pip install` needed).
- A browser automation tool/subagent able to visit `https://shop.tiktok.com` when running lookups interactively.
- **[lark-cli](https://github.com/larksuite/cli)** (optional, for automated Feishu spreadsheet reading & write-back).

## Quick Test / 本地演示测试

```bash
python scripts/prepare_feishu_contacts.py \
  --input-csv examples/sample_input.csv \
  --scraped-json examples/sample_scraped.json \
  --out-csv out/contacts_full.csv \
  --out-feishu-json out/feishu_cells.json
```

Expected output summary:
- `DemoShop Alpha` → `13800138000` (`跨境店｜A级`)
- `DemoShop Beta` → `+15550100123` (`本土店｜B级`)
- `DemoShop Gamma` → `未公开` (`未公开`)

## Usage Prompt Example / 触发示例

> 用 `tiktok-shop-merchant-finder` 技能，读取飞书表格 `<你的飞书表格URL>` 的第 `10–25` 行，按店铺名称去 TikTok Shop 官网查找商家公开电话号码并回填到 `商家联系方式` 列，同时导出一份包含邮箱和地址的本地 CSV。

## License

[MIT](LICENSE)
