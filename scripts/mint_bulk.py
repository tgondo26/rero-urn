#!/usr/bin/env python3
"""
Bulk URN:NBN:ID Minting dari CSV/JSON
======================================
Script Python untuk batch minting URN dari file data.
Berguna untuk migrasi koleksi existing ke sistem URN.

Penggunaan:
    python mint_bulk.py --file data.csv --api-url http://localhost/urn-api \
                        --api-key YOUR_KEY

Format CSV:
    document_pid,target_url,title,creator,publisher,publication_date,resource_type
    doc-001,https://...,Judul Buku,Nama Pengarang,Penerbit,2024,text

Author: tgondo26
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Optional

import httpx


def load_csv(filepath: str) -> list[dict]:
    rows = []
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def load_json(filepath: str) -> list[dict]:
    with open(filepath, encoding="utf-8") as f:
        return json.load(f)


def mint_urn(
    client: httpx.Client,
    api_url: str,
    api_key: str,
    record: dict,
    dry_run: bool = False,
) -> Optional[dict]:
    """Mint satu URN via API."""
    payload = {
        "document_pid": record.get("document_pid", ""),
        "target_url": record.get("target_url", ""),
        "title": record.get("title"),
        "creator": record.get("creator"),
        "publisher": record.get("publisher"),
        "publication_date": record.get("publication_date"),
        "resource_type": record.get("resource_type", "text"),
        "metadata": {
            "import_source": record.get("import_source", "bulk_import"),
        }
    }

    if dry_run:
        print(f"  [DRY RUN] Would mint: {payload['document_pid']} → {payload['target_url']}")
        return None

    try:
        resp = client.post(
            f"{api_url}/mint",
            json=payload,
            headers={"X-Api-Key": api_key},
            timeout=30.0,
        )
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 409:
            print(f"  [SKIP] {payload['document_pid']} sudah punya URN")
            return None
        else:
            print(f"  [ERROR] {payload['document_pid']}: HTTP {resp.status_code} - {resp.text[:200]}")
            return None
    except httpx.RequestError as e:
        print(f"  [ERROR] Network error untuk {payload['document_pid']}: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Bulk URN:NBN:ID Minting dari file CSV/JSON"
    )
    parser.add_argument("--file", "-f", required=True, help="Path ke file CSV atau JSON")
    parser.add_argument("--api-url", default="http://localhost/urn-api", help="URL URN Minting API")
    parser.add_argument("--api-key", required=True, help="API Key untuk autentikasi")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay antar request (detik)")
    parser.add_argument("--dry-run", action="store_true", help="Simulasi tanpa minting sungguhan")
    parser.add_argument("--output", "-o", help="Simpan hasil ke file JSON")
    args = parser.parse_args()

    filepath = Path(args.file)
    if not filepath.exists():
        print(f"File tidak ditemukan: {filepath}", file=sys.stderr)
        sys.exit(1)

    # Load data
    if filepath.suffix.lower() == ".json":
        records = load_json(str(filepath))
    else:
        records = load_csv(str(filepath))

    print(f"📚 Loaded {len(records)} records dari {filepath}")
    print(f"🎯 API: {args.api_url}")
    print(f"{'🔍 DRY RUN MODE' if args.dry_run else '🖨️  MINTING MODE'}")
    print("-" * 60)

    results = {"success": [], "skipped": [], "error": []}

    with httpx.Client() as client:
        for i, record in enumerate(records, 1):
            pid = record.get("document_pid", f"row-{i}")
            print(f"[{i}/{len(records)}] {pid}...")

            result = mint_urn(client, args.api_url, args.api_key, record, args.dry_run)

            if result:
                print(f"  ✓ URN: {result.get('urn')}")
                results["success"].append(result)
            elif args.dry_run:
                pass
            else:
                results["skipped"].append(pid)

            if i < len(records):
                time.sleep(args.delay)

    print("\n" + "=" * 60)
    print(f"✅ Berhasil  : {len(results['success'])}")
    print(f"⏭️  Dilewati : {len(results['skipped'])}")
    print(f"❌ Error    : {len(results['error'])}")

    if args.output and results["success"]:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(results["success"], f, indent=2, ensure_ascii=False, default=str)
        print(f"\n💾 Hasil disimpan ke: {args.output}")


if __name__ == "__main__":
    main()
