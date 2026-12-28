# TikTok Shop & Feishu Execution Runbook

Detailed reference notes for `tiktok-shop-merchant-finder`.

## 1. TikTok Shop Official Lookup Paths (US)

| Priority | Entry URL | Click Path | What to Read |
|---|---|---|---|
| **1. Direct Store** | `https://shop.tiktok.com/us/store/shop/<shop_id>` | Click shop name/header → `关于此店铺` (`About this shop`) → `商家信息` (`Seller / Business information`) | `Phone number`, `Email address`, `Address`, optional business/company name |
| **2. Shop Name Search** | `https://shop.tiktok.com/us` | Search exact `店铺名称` → verify matching shop card → enter store page → follow Priority 1 modal path | Same modal fields; record `store_url` |
| **3. PDP Fallback** | `https://shop.tiktok.com/us/pdp/<product_id>` | Scroll to `关于此商品` (`About this product`) → `安全与合规` (`Safety & compliance`) → `商家信息` | Same modal fields |

> Notes:
> - On `shop.tiktok.com`, many stores list `Phone number`, `Email address`, and `Address` inside the `商家信息` modal without a separate `Company name` field — leave `company_name` as `""`.
> - If a store displays no modal or blank phone, mark `phone: ""` (`未公开` in output) and move on. Do not guess contacts from third-party websites or unrelated brands.
> - Work in batches of **8–10 shops** per browser session with gentle pacing to avoid triggering anti-bot verification.

## 2. Phone Normalization & A/B/C Tier Rules

- **Phone formatting**:
  - Keep exact digits and international prefix (`+1...`, `+82...`, `+86...`, or 11-digit CN mobile `1[3-9]xxxxxxxxx`).
  - Strip spaces, dashes, and parentheses only when producing a clean dialable string — never drop a leading `+1` or alter digits.
  - Always store phone cells in Feishu with `number_format: "@"` (plain text) so `+15550100123` is not parsed as a formula (`=+1555...`).
- **Outreach tiering (`A级 / B级 / C级`)**:
  - **`A级`（优先直连）**: `shop_origin == "跨境店"`, OR Chinese mobile (`^(\+?86)?1[3-9]\d{9}$`), OR Chinese email domain (`@163.com`, `@qq.com`, `@126.com`, `@foxmail.com`, `@yeah.net`), OR China/Hong Kong address without a US `+1` phone.
  - **`B级`（本土直触达）**: Non-cross-border store with a direct/founder/personal email and reachable local phone.
  - **`C级`（公邮/站内跟进）**: Generic corporate/PR/support inbox (`support@`, `support-`, `info@`, `admin@`, `press@`, `marketplace`, `cc@`).
  - **Pitfall guard**: Always check `phone.startswith("+1")` before checking CN mobile regex prefixes — some US toll-free or area codes stripped of `+` can resemble Chinese 11-digit mobile prefixes.

## 3. Feishu `lark-cli` Operational Notes

- Always locate rows using `[row=N]` from `annotated_csv` and columns using `col_indices[j]`. Never count manually.
- On **Windows PowerShell 5.1**:
  - Invoke `lark-cli.cmd` (avoid PowerShell `.ps1` execution policy blocks).
  - Suppress update/skills notices if capturing JSON stdout:
    ```powershell
    $env:LARKSUITE_CLI_NO_UPDATE_NOTIFIER="1"
    $env:LARKSUITE_CLI_NO_SKILLS_NOTIFIER="1"
    ```
  - Pass `--cells "@./relative_file.json"` after `Set-Location` to the directory containing the JSON file (absolute `@C:\...` paths may be rejected).
  - Redirect large outputs with UTF-8 encoding (`Set-Content -Encoding UTF8`); handle UTF-16 BOM if created by PowerShell `>`.
- Always run `--dry-run` before live `sheets +cells-set`, then re-read the updated range with `sheets +csv-get` to verify row alignment and exact text values.
- If the sheet has dropdown validations on adjacent columns, do not touch them when writing only the phone column (`number_format: "@"`, `data_validation: null`).
