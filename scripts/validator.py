"""Deterministic validator and protobuf serializer for Silver Palace Viet Hoa."""

from __future__ import annotations

import re
from collections import Counter

# Non-gender angle tags (exact match required)
ANGLE_TAG_RE = re.compile(r"<(?!Gender\b)[^>]{1,120}>")
# Gender angle tags: <Gender M={...} F={...}>
GENDER_TAG_RE = re.compile(r"<Gender\s+M=\{([^}]+)\}\s+F=\{([^}]+)\}>")
# ICU PlayerGender syntax: {PlayerGender}|gender(A,B)
PLAYER_GENDER_RE = re.compile(r"\{PlayerGender\}\|gender\(([^,()]+),([^,()]+)\)")
# Placeholders outside <Gender ...> and {PlayerGender}|gender(...)
BRACE_PLACEHOLDER_RE = re.compile(
    r"\{(?:[0-9]+|PlayerName|SecondPlayerName)\}"
)
PRINTF_RE = re.compile(r"%[0-9.]*[sdif]")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def validate_pair(src_en: str, dst_vi: str) -> list[str]:
    """Return list of validation error codes; empty list means 100% valid."""
    errors: list[str] = []
    if not isinstance(dst_vi, str) or not dst_vi.strip():
        return ["empty_translation"]

    # 1. Exact non-Gender angle tags
    src_tags = Counter(ANGLE_TAG_RE.findall(src_en))
    dst_tags = Counter(ANGLE_TAG_RE.findall(dst_vi))
    if src_tags != dst_tags:
        missing = list((src_tags - dst_tags).elements())
        extra = list((dst_tags - src_tags).elements())
        errors.append(f"angle_tag_mismatch(missing={missing[:3]},extra={extra[:3]})")

    # 2. Structural <Gender M={...} F={...}> count
    src_g = GENDER_TAG_RE.findall(src_en)
    dst_g = GENDER_TAG_RE.findall(dst_vi)
    if len(src_g) != len(dst_g):
        errors.append(f"gender_tag_count(src={len(src_g)},dst={len(dst_g)})")
    # Also ensure no broken '<Gender' fragments remain
    if src_en.count("<Gender") != dst_vi.count("<Gender"):
        errors.append("broken_gender_tag_syntax")

    # 3. Structural {PlayerGender}|gender(A,B)
    src_pg = PLAYER_GENDER_RE.findall(src_en)
    dst_pg = PLAYER_GENDER_RE.findall(dst_vi)
    if len(src_pg) != len(dst_pg):
        errors.append(f"player_gender_count(src={len(src_pg)},dst={len(dst_pg)})")
    if src_en.count("{PlayerGender}") != dst_vi.count("{PlayerGender}"):
        errors.append("player_gender_token_mismatch")

    # 4. Exact brace placeholders {0}, {1}, {PlayerName}, {SecondPlayerName}
    src_br = Counter(BRACE_PLACEHOLDER_RE.findall(src_en))
    dst_br = Counter(BRACE_PLACEHOLDER_RE.findall(dst_vi))
    if src_br != dst_br:
        missing = list((src_br - dst_br).elements())
        extra = list((dst_br - src_br).elements())
        errors.append(f"placeholder_mismatch(missing={missing},extra={extra})")

    # 5. Printf placeholders
    src_pf = Counter(PRINTF_RE.findall(src_en))
    dst_pf = Counter(PRINTF_RE.findall(dst_vi))
    if src_pf != dst_pf:
        errors.append(f"printf_mismatch(src={dict(src_pf)},dst={dict(dst_pf)})")

    # 6. No stray Chinese characters unless source EN itself contained Chinese
    if CJK_RE.search(dst_vi) and not CJK_RE.search(src_en):
        errors.append("stray_cjk_chars")

    # 7. Unbalanced raw angle brackets if source didn't have unbalanced ones
    if (
        src_en.count("<") == src_en.count(">")
        and dst_vi.count("<") != dst_vi.count(">")
    ):
        errors.append("unbalanced_angle_brackets")

    return errors


def encode_varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def encode_len_delimited(field_no: int, payload: bytes) -> bytes:
    tag = (field_no << 3) | 2
    return encode_varint(tag) + encode_varint(len(payload)) + payload


def encode_varint_field(field_no: int, val: int) -> bytes:
    tag = (field_no << 3) | 0
    return encode_varint(tag) + encode_varint(val)


def serialize_text_data_proto(
    schema: str, rows: list[tuple[int, str]]
) -> bytes:
    """Serialize Silver Palace .data protobuf (field 1=schema, field 2=ARRAY)."""
    item_chunks: list[bytes] = []
    for rid, text in rows:
        item_body = encode_varint_field(1, rid) + encode_len_delimited(
            2, text.encode("utf-8")
        )
        item_chunks.append(encode_len_delimited(1, item_body))
    array_payload = b"".join(item_chunks)
    return encode_len_delimited(1, schema.encode("utf-8")) + encode_len_delimited(
        2, array_payload
    )
