"""Global QA audit for Silver Palace Vietnamese translations."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import build_and_install_viethoa as bvi  # noqa: E402

VIET_DIACRITIC_RE = re.compile(
    r"[ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝàáâãèéêìíòóôõùúýĂăĐđĨĩŨũƠơƯưẠ-ỹ]"
)


def main() -> None:
    uid_vi, uid_en, stats = bvi.load_all_translations()
    print("=== 1. OVERALL STATS ===")
    print(json.dumps(stats, indent=2))
    if stats["total_unique"] == 0:
        print("[INFO] No work/batches present; skipping batch-level QA.")
        return

    literal_bs_n = []
    identical_long = []
    suspicious_english = []
    for uid, vi in uid_vi.items():
        en = uid_en[uid]
        if "\\n" in vi and "\\n" not in en:
            literal_bs_n.append((uid, en[:60], vi[:60]))
        clean_en = re.sub(r"<[^>]+>|\{[^}]+\}", "", en).strip()
        if len(clean_en) >= 25 and vi.strip() == en.strip():
            identical_long.append((uid, en[:90]))
        elif (
            len(clean_en) >= 40
            and not VIET_DIACRITIC_RE.search(vi)
            and re.search(
                r"\b(the|and|that|with|from|this|have|you|your)\b", vi, re.I
            )
        ):
            suspicious_english.append((uid, en[:70], vi[:70]))

    print("\n=== 2. GLOBAL QA AUDIT ===")
    print(f"  Literal \\\\n remaining      : {len(literal_bs_n)}")
    print(f"  Identical long (>=25c) EN  : {len(identical_long)}")
    print(f"  Suspicious EN-only (>=40c) : {len(suspicious_english)}")


if __name__ == "__main__":
    main()
