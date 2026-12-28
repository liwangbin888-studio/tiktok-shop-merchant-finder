#!/usr/bin/env python3
"""Normalize TikTok Shop merchant contacts, assign A/B/C outreach tiers,
export a full local CSV archive, and build a Feishu +cells-set JSON payload.

Zero external dependencies (Python 3.9+ standard library only).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path


def read_text_auto(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def norm_shop_name(name: str) -> str:
    s = re.sub(r"（.*?）|\(.*?\)", "", name or "")
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", s.lower())


def clean_phone(raw_phone: str) -> str:
    s = (raw_phone or "").strip()
    if not s or s in ("未公开", "-", "/", "N/A", "none"):
        return ""
    keep_plus = s.startswith("+")
    digits = re.sub(r"\D+", "", s)
    if not digits:
        return ""
    return f"+{digits}" if keep_plus else digits


def classify_tier(shop_origin: str, phone: str, email: str, address: str) -> str:
    origin = (shop_origin or "").strip()
    p = (phone or "").strip()
    e = (email or "").strip().lower()
    a = (address or "").strip().lower()

    is_cn_mobile = (not p.startswith("+1")) and bool(re.match(r"^(\+?86)?1[3-9]\d{9}$", p))
    is_cn_addr = ("china" in a) or ("hong kong" in a)
    is_cn_email = any(k in e for k in ("@163.com", "@qq.com", "@126.com", "@foxmail.com", "@yeah.net"))

    if origin == "跨境店" or is_cn_mobile or is_cn_email or (is_cn_addr and not p.startswith("+1")):
        return "A级"
    if not p and not e:
        return "未知"
    generic_markers = ("support-", "support@", "info@", "admin@", "press@", "marketplace", "cc@")
    return "C级" if any(m in e for m in generic_markers) else "B级"


def load_scraped_index(path: Path) -> dict[str, dict]:
    records = json.loads(read_text_auto(path))
    if not isinstance(records, list):
        raise ValueError("scraped-json must be a JSON array of objects")
    index: dict[str, dict] = {}
    for rec in records:
        key = norm_shop_name(rec.get("shop_name", ""))
        if key:
            index[key] = rec
    return index


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Join Feishu shop rows with TikTok Shop scraped contacts and export CSV + Feishu JSON."
    )
    parser.add_argument("--input-csv", required=True, help="Input CSV exported from Feishu sheet.")
    parser.add_argument("--scraped-json", required=True, help="JSON array of scraped TikTok Shop contacts.")
    parser.add_argument("--out-csv", required=True, help="Output path for full local contact archive CSV.")
    parser.add_argument("--out-feishu-json", required=True, help="Output path for Feishu +cells-set JSON matrix.")
    parser.add_argument("--shop-col", default="店铺名称", help="Header name of shop column (default: 店铺名称).")
    parser.add_argument("--origin-col", default="店铺归属", help="Optional shop origin column (default: 店铺归属).")
    parser.add_argument("--row-col", default="row_num", help="Optional Feishu row number column (default: row_num).")
    args = parser.parse_args()

    input_csv = Path(args.input_csv)
    scraped_idx = load_scraped_index(Path(args.scraped_json))

    rows_in = list(csv.DictReader(read_text_auto(input_csv).splitlines()))
    if not rows_in:
        raise ValueError(f"No data rows found in {input_csv}")

    out_rows = []
    feishu_matrix = []
    tier_counts: Counter[str] = Counter()
    found_phones = 0
    matched = 0

    for idx, row in enumerate(rows_in, start=1):
        shop_name = (row.get(args.shop_col) or "").strip()
        row_num = (row.get(args.row_col) or str(idx)).strip()
        key = norm_shop_name(shop_name)
        hit = scraped_idx.get(key)

        if hit:
            matched += 1
            phone = clean_phone(hit.get("phone", ""))
            email = (hit.get("email") or "").strip()
            company = (hit.get("company_name") or "").strip()
            address = (hit.get("address") or "").strip()
            store_url = (hit.get("store_url") or "").strip()
            origin = (hit.get("shop_origin") or row.get(args.origin_col) or "未知").strip()
            tier = classify_tier(origin, phone, email, address)
            status = "已找到电话" if phone else ("仅找到其他信息" if (email or address) else "未公开")
        else:
            phone = ""
            email = ""
            company = ""
            address = ""
            store_url = ""
            origin = (row.get(args.origin_col) or "未知").strip()
            tier = "未知"
            status = "未匹配到结果"

        if phone:
            found_phones += 1
        tier_counts[tier] += 1

        display_phone = phone if phone else "未公开"
        note = f"{origin}｜{tier}" if tier != "未知" else origin

        out_rows.append(
            {
                "row_num": row_num,
                "店铺名称": shop_name,
                "店铺归属": origin,
                "建联分级": tier,
                "抓取状态": status,
                "商家电话": display_phone,
                "商家邮箱": email,
                "公司名称": company,
                "商家地址": address,
                "店铺主页": store_url,
                "飞书备注建议": note,
            }
        )

        feishu_matrix.append(
            [
                {
                    "value": display_phone,
                    "cell_styles": {
                        "font_size": 10,
                        "number_format": "@",
                        "vertical_alignment": "middle",
                    },
                    "data_validation": None,
                }
            ]
        )

    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "row_num",
        "店铺名称",
        "店铺归属",
        "建联分级",
        "抓取状态",
        "商家电话",
        "商家邮箱",
        "公司名称",
        "商家地址",
        "店铺主页",
        "飞书备注建议",
    ]
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    out_feishu = Path(args.out_feishu_json)
    out_feishu.parent.mkdir(parents=True, exist_ok=True)
    out_feishu.write_text(json.dumps(feishu_matrix, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"Done: total={len(out_rows)}, matched={matched}, phones_found={found_phones}, "
        f"unpublicized={len(out_rows) - found_phones}, tiers={dict(tier_counts)}"
    )
    print(f"CSV: {out_csv}")
    print(f"Feishu JSON: {out_feishu}")


if __name__ == "__main__":
    main()
