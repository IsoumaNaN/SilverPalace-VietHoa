"""Portable Silver Palace Vietnamese Localization Builder, Repacker & Installer."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import validator  # noqa: E402

WORK_DIR = REPO_ROOT / "work"
TOOLS_DIR = REPO_ROOT / "tools"
DIST_DIR = REPO_ROOT / "dist"
STAGE_DIR = WORK_DIR / "stage_pak"
LOCAL_PAK_TOOL = TOOLS_DIR / "sp_pak_tool.exe"
MOD_PAK_NAME = "pakchunk999-VietHoa_999_P.pak"
MAIN_AES_KEY = (
    "0x3389B9E5E78537D4E1F2A5955DDB390DE62A20AF5AED733E52B1FC7C93E2F6BA"
)

SPLOCALCONTENT_UPLUGIN = {
    "FileVersion": 3,
    "Version": 1,
    "VersionName": "1.0",
    "FriendlyName": "SpLocalContent",
    "Description": "Silver Palace Local Content Mod Plugin (Viet Hoa)",
    "Category": "Mod",
    "CreatedBy": "SilverPalace-VietHoa",
    "CreatedByURL": "https://github.com/IsoumaNaN/SilverPalace-VietHoa",
    "DocsURL": "",
    "MarketplaceURL": "",
    "SupportURL": "",
    "CanContainContent": True,
    "IsBetaVersion": False,
    "IsExperimentalVersion": False,
    "Installed": False,
    "EnabledByDefault": True,
}


def detect_game_root() -> Path:
    """Auto-detect Silver Palace installation directory across common paths."""
    cfg_path = REPO_ROOT / "launcher_config.json"
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            saved = Path(str(cfg.get("game_root", "")))
            if is_valid_game_root(saved):
                return saved
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[WARN] Could not read {cfg_path.name}: {exc}", file=sys.stderr)

    rel_candidates = [
        r"SilverPalace\SilverPalaceGamesGlobal\Silver Palace",
        r"SilverPalaceGamesGlobal\Silver Palace",
        r"SilverPalaceLauncherGlobal\Silver Palace",
        r"Games\SilverPalace\SilverPalaceGamesGlobal\Silver Palace",
        r"Games\Silver Palace",
        r"Program Files\SilverPalaceLauncherGlobal\Silver Palace",
        r"Program Files (x86)\SilverPalaceLauncherGlobal\Silver Palace",
    ]
    for drive in ("E", "D", "C", "F", "G"):
        for rel in rel_candidates:
            cand = Path(f"{drive}:\\{rel}")
            if is_valid_game_root(cand):
                return cand
    return Path(r"E:\SilverPalace\SilverPalaceGamesGlobal\Silver Palace")


def is_valid_game_root(path: Path) -> bool:
    return (
        path.exists()
        and (path / "SilverPalace").is_dir()
        and (
            (path / "SilverPalaceClient.exe").exists()
            or (path / "SilverPalace/Content/Paks").is_dir()
        )
    )


def ensure_pak_tool() -> Path:
    if not LOCAL_PAK_TOOL.exists():
        raise SystemExit(f"[!] sp_pak_tool.exe missing at {LOCAL_PAK_TOOL}")
    return LOCAL_PAK_TOOL


def read_varint(buf: bytes, pos: int) -> tuple[int, int]:
    val = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7


def parse_text_data_proto(data: bytes) -> tuple[str, list[tuple[int, str]]]:
    pos = 0
    schema = ""
    payload = b""
    while pos < len(data):
        tag, pos = read_varint(data, pos)
        fno = tag >> 3
        wt = tag & 7
        if wt == 2:
            ln, pos = read_varint(data, pos)
            val = data[pos : pos + ln]
            pos += ln
            if fno == 1:
                schema = val.decode("utf-8")
            elif fno == 2:
                payload = val
        elif wt == 0:
            _, pos = read_varint(data, pos)
        else:
            raise ValueError(f"Unexpected outer wire {wt}")

    rows: list[tuple[int, str]] = []
    p = 0
    while p < len(payload):
        tag, p = read_varint(payload, p)
        if (tag >> 3) != 1 or (tag & 7) != 2:
            raise ValueError(f"Unexpected array tag {tag:#x}")
        ln, p = read_varint(payload, p)
        item = payload[p : p + ln]
        p += ln
        ip = 0
        rid = 0
        txt = ""
        while ip < len(item):
            itag, ip = read_varint(item, ip)
            fno = itag >> 3
            wt = itag & 7
            if wt == 0:
                v, ip = read_varint(item, ip)
                if fno == 1:
                    rid = v
            elif wt == 2:
                vln, ip = read_varint(item, ip)
                vb = item[ip : ip + vln]
                ip += vln
                if fno == 2:
                    txt = vb.decode("utf-8")
            else:
                raise ValueError(f"Unexpected item wire {wt}")
        rows.append((rid, txt))
    return schema, rows


def load_all_translations() -> tuple[dict[str, str], dict[str, str], dict[str, int]]:
    uid_en: dict[str, str] = {}
    batches_dir = WORK_DIR / "batches"
    if batches_dir.exists():
        for bfile in sorted(batches_dir.glob("*.json")):
            for it in json.loads(bfile.read_text(encoding="utf-8")):
                uid_en[str(it["uid"])] = str(it["en"])

    uid_vi: dict[str, str] = {}
    invalid_cnt = 0
    trans_dir = WORK_DIR / "translated"
    if trans_dir.exists():
        for tfile in sorted(trans_dir.glob("*.json")):
            data = json.loads(tfile.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            for uid, vi in data.items():
                en = uid_en.get(uid)
                if en is None:
                    continue
                vi_s = str(vi)
                if "\\n" not in en and "\\n" in vi_s:
                    vi_s = vi_s.replace("\\n", "\n")
                errs = validator.validate_pair(en, vi_s)
                if errs:
                    invalid_cnt += 1
                    continue
                uid_vi[uid] = vi_s

    stats = {
        "total_unique": len(uid_en),
        "translated_valid": len(uid_vi),
        "missing": len(uid_en) - len(uid_vi),
        "invalid_rejected": invalid_cnt,
    }
    return uid_vi, uid_en, stats


def load_manifest() -> dict[str, object]:
    mpath = DIST_DIR / "viethoa_manifest.json"
    if not mpath.exists():
        return {}
    return json.loads(mpath.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_install_status(game_root: Path) -> dict[str, object]:
    dist_pak = DIST_DIR / "SpLocalContent/Content/Paks/WindowsClient" / MOD_PAK_NAME
    dst_mod = game_root / "SilverPalace/Mods/SpLocalContent"
    dst_pak = dst_mod / "Content/Paks/WindowsClient" / MOD_PAK_NAME
    dst_uplugin = dst_mod / "SpLocalContent.uplugin"
    manifest = load_manifest()

    dist_exists = dist_pak.exists()
    inst_exists = dst_pak.exists()
    dist_hash = sha256_file(dist_pak) if dist_exists else ""
    inst_hash = sha256_file(dst_pak) if inst_exists else ""

    if not inst_exists:
        state = "NOT_INSTALLED"
    elif dist_exists and inst_hash == dist_hash and dst_uplugin.exists():
        state = "INSTALLED_MATCH"
    elif not dst_uplugin.exists():
        state = "MISSING_UPLUGIN"
    else:
        state = "OUTDATED"

    return {
        "state": state,
        "game_root_valid": is_valid_game_root(game_root),
        "dist_pak_exists": dist_exists,
        "installed_pak_exists": inst_exists,
        "uplugin_exists": dst_uplugin.exists(),
        "dist_sha256": dist_hash,
        "installed_sha256": inst_hash,
        "encrypted": bool(manifest.get("encrypted", False)),
        "manifest": manifest,
    }


def cmd_status() -> int:
    if not (WORK_DIR / "batches_index.json").exists():
        manifest = load_manifest()
        if manifest:
            print("=== SILVER PALACE VIET HOA (DIST BUILD) ===")
            print(json.dumps(manifest, indent=2, ensure_ascii=False))
            return 0
        print("[!] No work/ or dist/ build data found.")
        return 1

    uid_vi, _uid_en, stats = load_all_translations()
    index = json.loads((WORK_DIR / "batches_index.json").read_text(encoding="utf-8"))
    by_grp: dict[str, dict[str, int]] = {}
    for b in index:
        grp = str(b["group"])
        g = by_grp.setdefault(
            grp, {"batches": 0, "done_batches": 0, "items": 0, "vi": 0}
        )
        g["batches"] += 1
        items = json.loads(
            (WORK_DIR / "batches" / f"{b['batch_id']}.json").read_text(encoding="utf-8")
        )
        g["items"] += len(items)
        ok_cnt = sum(1 for it in items if it["uid"] in uid_vi)
        g["vi"] += ok_cnt
        if ok_cnt == len(items):
            g["done_batches"] += 1

    pct = (
        100.0 * stats["translated_valid"] / stats["total_unique"]
        if stats["total_unique"]
        else 0.0
    )
    print("=== SILVER PALACE VIET HOA PROGRESS ===")
    print(
        f"Overall: {stats['translated_valid']:,}/{stats['total_unique']:,} "
        f"({pct:.2f}%) | missing={stats['missing']:,} | "
        f"rejected={stats['invalid_rejected']}"
    )
    for grp, g in by_grp.items():
        gpct = 100.0 * g["vi"] / g["items"] if g["items"] else 0.0
        print(
            f"  {grp:10s}: {g['vi']:6,}/{g['items']:6,} ({gpct:6.2f}%) | "
            f"batches={g['done_batches']:3d}/{g['batches']:3d}"
        )
    return 0


def cmd_verify(game_root: Path) -> int:
    """Verify UE5 Pak v11 structure via sp_pak_tool and compare installed SHA-256."""
    pak_tool = ensure_pak_tool()
    dist_pak = DIST_DIR / "SpLocalContent/Content/Paks/WindowsClient" / MOD_PAK_NAME
    if not dist_pak.exists():
        print(f"[!] Built pak not found at {dist_pak}")
        return 1

    res_v = subprocess.run(  # noqa: S603
        [str(pak_tool), "verify", str(dist_pak)],
        capture_output=True,
        text=True,
        check=False,
    )
    if res_v.returncode != 0:
        print(f"[!] sp_pak_tool verify failed: {res_v.stderr.strip()}")
        return 2
    print(res_v.stdout.strip())

    st = get_install_status(game_root)
    print(f"[DIST SHA256] {st['dist_sha256']}")
    if st["installed_pak_exists"]:
        print(f"[GAME SHA256] {st['installed_sha256']}")
        print(f"[STATUS]      {st['state']}")
    else:
        print("[STATUS]      NOT_INSTALLED (chua cai vao thu muc game)")
    return 0


def cmd_pack(allow_partial: bool) -> int:
    if not (WORK_DIR / "file_map.json").exists():
        print("[!] work/ source not present; cannot rebuild from JSON.")
        return 1

    pak_tool = ensure_pak_tool()
    uid_vi, uid_en, stats = load_all_translations()
    if stats["missing"] > 0 and not allow_partial:
        print(
            f"[!] Refusing strict pack: {stats['missing']:,} unique strings missing "
            "(pass --allow-partial for preview build)."
        )
        return 2

    file_specs = json.loads((WORK_DIR / "file_map.json").read_text(encoding="utf-8"))
    if STAGE_DIR.exists():
        shutil.rmtree(STAGE_DIR)
    bin_dir = STAGE_DIR / "SilverPalace/Content/TableData/Binary/Client"
    bin_dir.mkdir(parents=True, exist_ok=True)

    packed_files = 0
    total_rows_vi = 0
    total_rows_en_fallback = 0
    total_rows_raw = 0

    for spec in file_specs:
        fname = str(spec["en_file"])
        schema = str(spec["schema"])
        out_rows: list[tuple[int, str]] = []
        f_vi = 0
        f_fb = 0
        for r in spec["rows"]:
            rid = int(r["id"])
            uid = r["uid"]
            if uid is None:
                out_rows.append((rid, str(r["raw"])))
                total_rows_raw += 1
            elif uid in uid_vi:
                out_rows.append((rid, uid_vi[uid]))
                f_vi += 1
                total_rows_vi += 1
            else:
                out_rows.append((rid, uid_en[uid]))
                f_fb += 1
                total_rows_en_fallback += 1

        if f_vi == 0:
            continue

        proto_bytes = validator.serialize_text_data_proto(schema, out_rows)
        rt_schema, rt_rows = parse_text_data_proto(proto_bytes)
        if rt_schema != schema or rt_rows != out_rows:
            raise RuntimeError(f"Protobuf round-trip mismatch on {fname}!")

        (bin_dir / fname).write_bytes(proto_bytes)
        packed_files += 1
        print(
            f"  [PROTO OK] {fname:32s} | {len(proto_bytes):9,}B | "
            f"vi={f_vi:6,} | fallback_en={f_fb:5,}"
        )

    mod_root = DIST_DIR / "SpLocalContent"
    paks_out = mod_root / "Content/Paks/WindowsClient"
    paks_out.mkdir(parents=True, exist_ok=True)
    (mod_root / "SpLocalContent.uplugin").write_text(
        json.dumps(SPLOCALCONTENT_UPLUGIN, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    out_pak = paks_out / MOD_PAK_NAME
    pack_cmd = [str(pak_tool), "pack", str(STAGE_DIR), str(out_pak), "../../../"]
    verify_cmd = [str(pak_tool), "verify", str(out_pak)]

    res_pack = subprocess.run(pack_cmd, capture_output=True, text=True, check=False)  # noqa: S603
    if res_pack.returncode != 0:
        raise RuntimeError(f"sp_pak_tool pack failed: {res_pack.stderr}")
    print(res_pack.stdout.strip())

    res_ver = subprocess.run(verify_cmd, capture_output=True, text=True, check=False)  # noqa: S603
    if res_ver.returncode != 0:
        raise RuntimeError(f"sp_pak_tool verify failed: {res_ver.stderr}")
    print(res_ver.stdout.strip())

    if STAGE_DIR.exists():
        shutil.rmtree(STAGE_DIR)

    sha256 = sha256_file(out_pak)
    manifest = {
        "pak_name": MOD_PAK_NAME,
        "pak_size": out_pak.stat().st_size,
        "pak_sha256": sha256,
        "encrypted": False,
        "packed_data_files": packed_files,
        "rows_vietnamese": total_rows_vi,
        "rows_en_fallback": total_rows_en_fallback,
        "rows_preserved_raw": total_rows_raw,
        "unique_stats": stats,
    }
    (DIST_DIR / "viethoa_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"\n>>> PACK COMPLETE: {out_pak} ({out_pak.stat().st_size:,}B, "
        f"SHA256={sha256[:16]}...) <<<"
    )
    return 0


def cmd_install(game_root: Path) -> int:
    if not is_valid_game_root(game_root):
        print(f"[!] Khong tim thay thu muc game hop le: {game_root}")
        return 1
    src_mod = DIST_DIR / "SpLocalContent"
    src_pak = src_mod / "Content/Paks/WindowsClient" / MOD_PAK_NAME
    if not src_pak.exists():
        print("[!] Mod pak not built yet. Run `pack` first.")
        return 1
    dst_mod = game_root / "SilverPalace/Mods/SpLocalContent"
    dst_paks = dst_mod / "Content/Paks/WindowsClient"
    dst_paks.mkdir(parents=True, exist_ok=True)
    dst_uplugin = dst_mod / "SpLocalContent.uplugin"
    if not dst_uplugin.exists():
        shutil.copy2(src_mod / "SpLocalContent.uplugin", dst_uplugin)
    dst_pak = dst_paks / MOD_PAK_NAME
    shutil.copy2(src_pak, dst_pak)
    if sha256_file(src_pak) != sha256_file(dst_pak):
        print("[!] SHA-256 verification failed after copy!")
        return 2
    print(f"[INSTALLED] {dst_pak}")
    print(f"[PLUGIN]    {dst_uplugin}")
    print("[SHA256]    VERIFIED OK")
    print("[NOTE]      Chon Text Language = English trong game de bat Tieng Viet.")
    return 0


def cmd_uninstall(game_root: Path) -> int:
    dst_mod = game_root / "SilverPalace/Mods/SpLocalContent"
    dst_pak = dst_mod / "Content/Paks/WindowsClient" / MOD_PAK_NAME
    if dst_pak.exists():
        dst_pak.unlink()
        print(f"[REMOVED] {dst_pak}")
    else:
        print("[INFO] Viet Hoa pak was not installed.")
    paks_dir = dst_mod / "Content/Paks/WindowsClient"
    if paks_dir.exists() and not any(paks_dir.glob("*.pak")):
        shutil.rmtree(dst_mod, ignore_errors=True)
        print(f"[CLEANED] Removed empty {dst_mod}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Silver Palace Viet Hoa Builder & Installer"
    )
    parser.add_argument("--game-root", type=Path, default=detect_game_root())
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="Show translation progress or manifest")
    p_pack = sub.add_parser("pack", help="Validate, serialize .data, and build .pak")
    p_pack.add_argument("--allow-partial", action="store_true")
    sub.add_parser("verify", help="Verify UE5 Pak v11 integrity and SHA-256")
    sub.add_parser("install", help="Install SpLocalContent Viet Hoa mod")
    sub.add_parser("uninstall", help="Remove Viet Hoa mod cleanly")

    args = parser.parse_args()
    if args.cmd == "status":
        raise SystemExit(cmd_status())
    if args.cmd == "pack":
        raise SystemExit(cmd_pack(args.allow_partial))
    if args.cmd == "verify":
        raise SystemExit(cmd_verify(args.game_root))
    if args.cmd == "install":
        raise SystemExit(cmd_install(args.game_root))
    if args.cmd == "uninstall":
        raise SystemExit(cmd_uninstall(args.game_root))


if __name__ == "__main__":
    main()
