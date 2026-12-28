---
name: tiktok-shop-merchant-finder
description: >-
  Use this skill when the user provides a Feishu/Lark spreadsheet containing TikTok Shop
  store names (and optional product links) and asks to find publicly listed merchant contact
  information (such as phone numbers, emails, and business addresses) on the official TikTok
  Shop website and optionally write the phone numbers back to Feishu.
---

# TikTok Shop Merchant Finder

Find publicly displayed merchant contact details (phone, email, business address) on official TikTok Shop pages for stores listed in a Feishu/Lark spreadsheet, normalize phone formatting and outreach tier (`A级 / B级 / C级`), export a local CSV archive, and safely write phone numbers back to Feishu as plain text (`number_format: "@"`).

## Non-Negotiable Rules

1. **Public info only**: Extract only information publicly shown in TikTok Shop's `关于此店铺 -> 商家信息` (`About this shop -> Business/Seller information`) modal or PDP `安全与合规 -> 商家信息` modal.
2. **Never fabricate or guess**: If a field is missing or unpublicized, record `""` in JSON and `"未公开"` for phone display.
3. **Respect access controls**: Never solve or bypass CAPTCHAs, login prompts, or anti-bot challenges. Pause immediately and ask the user to complete verification in the visible browser pane, then resume.
4. **Preserve Feishu integrity**: Read actual `[row=N]` indices and `col_indices` before writing. Always apply `number_format: "@"` to phone cells so `+1...` or long digits are not turned into scientific notation or formulas. Never overwrite existing non-empty contact cells unless explicitly asked to refresh.
5. **Keep detailed PII local**: By default, write only the **phone number** (or `未公开`) to the Feishu contact column, and store full emails, company names, addresses, and store URLs in the local CSV archive.

## Workflow

Read [references/tiktok-feishu-runbook.md](./references/tiktok-feishu-runbook.md) for DOM modal paths, tiering rules, and Windows PowerShell `lark-cli` pitfalls.

### Step 1: Read & Prepare the Shop List from Feishu

1. Read headers (`A1:AF3` or actual header region) and target rows from the user-provided Feishu sheet URL via `lark-cli sheets +csv-get`.
2. Identify column letters dynamically from `col_indices`:
   - `店铺名称` (required)
   - `tiktok产品链接` / PDP URL (optional — extract `product_id` when present)
   - `商家联系方式` (target column for write-back)
   - `备注` (optional, for tier/watchpoint notes)
3. Skip rows that already have a contact value unless the user requests refreshing them.
4. Deduplicate lookup work by normalized shop name so the same shop is only visited once, then map results back to all matching rows.

### Step 2: Look Up Public Merchant Info on Official TikTok Shop

Process stores in gentle batches of **8–10 shops** (single-tab pacing to reduce rate limiting/CAPTCHAs). For each unique shop:

1. **Direct path (preferred when `shop_id` is known)**: Open `https://shop.tiktok.com/us/store/shop/<shop_id>`.
2. **Search path (when only `店铺名称` is provided)**: Open `https://shop.tiktok.com/us`, search the exact `店铺名称`, and confirm the store listing matches the shop name (and product/brand when a PDP link is available).
3. **PDP fallback (when `product_id` is known and store modal lacks info)**: Open `https://shop.tiktok.com/us/pdp/<product_id>` → `关于此商品` → `安全与合规` → `商家信息`.
4. Inside the store page, click the **shop name / header** → **`关于此店铺` (`About this shop`)** → **`商家信息` (`Business / Seller information`)** modal and extract verbatim:
   - `phone` (keep exact digits and leading `+` if shown)
   - `email`
   - `company_name` (if displayed)
   - `address`
   - `store_url`
   - `shop_origin` (`"跨境店"` or `"本土店"` if known from the input sheet, otherwise `"未知"`)
5. If a store has no publicized phone/email in the modal, record `phone: ""` and move on immediately (do not loop or retry endlessly).
6. Save all scraped records to a JSON file matching [examples/sample_scraped.json](./examples/sample_scraped.json).

### Step 3: Normalize, Classify Tier & Build Outputs

Run the zero-dependency helper script [scripts/prepare_feishu_contacts.py](./scripts/prepare_feishu_contacts.py):

```bash
python scripts/prepare_feishu_contacts.py \
  --input-csv <exported_input.csv> \
  --scraped-json <scraped_contacts.json> \
  --out-csv <contacts_full.csv> \
  --out-feishu-json <feishu_phone_cells.json>
```

Verify the script summary reports:
- total rows matched vs unmatched
- phone coverage (`publicized` vs `未公开`)
- tier distribution (`A级` / `B级` / `C级` / `未知`)
- zero malformed or formula-prefixed phone values (leading `+` is safe because `number_format` is `"@"`).

### Step 4: Write Back to Feishu & Verify

1. Inspect the exact target range (e.g. `AA10:AA25`) before writing to confirm rows match `[row=N]`.
2. Run `lark-cli sheets +cells-set` with `--dry-run` first, using a relative `@./filename.json` path (after `cd` into the output directory), then execute live write.
3. Read back the exact range via `lark-cli sheets +csv-get` to verify row count, exact phone text preservation (no dropped leading zeros or scientific notation), and no shifted rows.
4. Report concisely: total checked, phones found, `未公开` count, `A/B/C` tier breakdown, Feishu revision, and local CSV path.
