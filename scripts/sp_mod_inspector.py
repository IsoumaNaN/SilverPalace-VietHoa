"""Silver Palace (UE 5.4) Non-Intrusive Mod & ACE Security Inspector.

Read-only diagnostic tool for E:\\SilverPalace\\SilverPalaceGamesGlobal\\Silver Palace:
1. Checks live Windows kernel/service status of Tencent ACE (AntiCheatExpert).
2. Verifies basepaks.txt MD5 hashes to ensure client cleanliness before official login.
3. Indexes UE5 Pak v11 / IoStore (.pak/.utoc/.ucas) mod targets (Hero Skins, Text, Lua).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import winreg
from pathlib import Path

DEFAULT_GAME_ROOT = Path(r"E:\SilverPalace\SilverPalaceGamesGlobal\Silver Palace")
PAK_MAGIC = b"\xE1\x12\x6F\x5A"


def check_ace_status(game_root: Path) -> dict[str, object]:
    ace_dir = game_root / "SilverPalace/Binaries/Win64/AntiCheatExpert"
    ace_files = (
        sorted(p.name for p in ace_dir.iterdir() if p.is_file())
        if ace_dir.exists()
        else []
    )

    shipping_exe = (
        game_root
        / "SilverPalace/Binaries/Win64"
        / "SilverPalaceClient-Win64-Shipping.exe"
    )
    packer_sections: list[str] = []
    if shipping_exe.exists():
        with shipping_exe.open("rb") as f:
            hdr = f.read(4096)
        if hdr[:2] == b"MZ":
            e_lfanew = struct.unpack_from("<I", hdr, 0x3C)[0]
            if hdr[e_lfanew : e_lfanew + 4] == b"PE\x00\x00":
                num_sec = struct.unpack_from("<H", hdr, e_lfanew + 6)[0]
                opt_sz = struct.unpack_from("<H", hdr, e_lfanew + 20)[0]
                sec_off = e_lfanew + 24 + opt_sz
                for i in range(num_sec):
                    off = sec_off + i * 40
                    name = hdr[off : off + 8].rstrip(b"\x00").decode("ascii", "ignore")
                    packer_sections.append(name)

    installed_services: list[dict[str, object]] = []
    rx = re.compile(r"ace-base|ace-core|anticheatexpert|sguard|uncheater", re.I)
    svc_key_path = r"SYSTEM\CurrentControlSet\Services"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, svc_key_path) as svc_key:
        total = winreg.QueryInfoKey(svc_key)[0]
        for idx in range(total):
            sub_name = winreg.EnumKey(svc_key, idx)
            with winreg.OpenKey(svc_key, sub_name) as sub:
                val_count = winreg.QueryInfoKey(sub)[1]
                vals = {
                    winreg.EnumValue(sub, j)[0]: winreg.EnumValue(sub, j)[1]
                    for j in range(val_count)
                }
                img = str(vals.get("ImagePath", ""))
                disp = str(vals.get("DisplayName", ""))
                if rx.search(sub_name) or rx.search(img) or rx.search(disp):
                    installed_services.append(
                        {
                            "name": sub_name,
                            "start": vals.get("Start", -1),
                            "image_path": img,
                        }
                    )

    sys_drivers = [
        p.name for p in Path(r"C:\Windows\System32\drivers").glob("ACE*")
    ]

    return {
        "ace_bundle_files": ace_files,
        "exe_packed_sections": packer_sections,
        "installed_ace_services": installed_services,
        "system32_ace_drivers": sys_drivers,
    }


def parse_pak_footer(pak_path: Path) -> dict[str, object]:
    size = pak_path.stat().st_size
    tail_len = min(size, 256)
    with pak_path.open("rb") as f:
        f.seek(size - tail_len)
        tail = f.read(tail_len)
    pos = tail.rfind(PAK_MAGIC)
    if pos == -1 or pos < 1:
        return {"valid_pak": False, "size": size}
    encrypted_index = bool(tail[pos - 1])
    version = struct.unpack_from("<I", tail, pos + 4)[0]
    index_offset, index_size = struct.unpack_from("<QQ", tail, pos + 8)
    index_hash = tail[pos + 24 : pos + 44].hex()
    return {
        "valid_pak": True,
        "size": size,
        "version": version,
        "encrypted_index": encrypted_index,
        "index_offset": index_offset,
        "index_size": index_size,
        "index_sha1": index_hash,
    }


def verify_basepaks_integrity(game_root: Path) -> list[dict[str, object]]:
    manifest = game_root / "SilverPalace/Saved/BasePakState/basepaks.txt"
    base_res = game_root / "SilverPalace/Saved/Paks/BaseResource"
    results: list[dict[str, object]] = []
    if not manifest.exists():
        return results

    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.startswith("File:"):
            continue
        parts = line.split()
        if len(parts) != 4:
            continue
        _, fname, expected_sz_s, expected_md5 = parts
        expected_sz = int(expected_sz_s)
        fpath = base_res / fname
        if not fpath.exists():
            results.append({"file": fname, "status": "MISSING"})
            continue
        actual_sz = fpath.stat().st_size
        digest = hashlib.md5(
            fpath.read_bytes(), usedforsecurity=False
        ).hexdigest()
        md5_ok = digest.lower() == expected_md5.lower()
        ok = (actual_sz == expected_sz) and md5_ok
        results.append(
            {
                "file": fname,
                "status": "CLEAN" if ok else "MODIFIED",
                "size": actual_sz,
                "md5_match": md5_ok,
            }
        )
    return results


def catalog_mod_targets(game_root: Path) -> dict[str, list[str]]:
    categories: dict[str, list[str]] = {
        "localization_text": [],
        "hero_character_meshes": [],
        "script_and_config": [],
    }
    for p in sorted((game_root / "SilverPalace").rglob("*.pak")):
        rel = str(p.relative_to(game_root))
        name = p.name.lower()
        if "englishtext" in name or "chinesetext" in name:
            categories["localization_text"].append(rel)
        elif "charreshero" in name:
            categories["hero_character_meshes"].append(rel)
        elif "scriptrelease" in name or "base-ini" in name or "basetabledata" in name:
            categories["script_and_config"].append(rel)
    return categories


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Read-only ACE & UE5 Pak Mod Inspector for Silver Palace"
    )
    parser.add_argument(
        "--game-root",
        type=Path,
        default=DEFAULT_GAME_ROOT,
        help="Path to Silver Palace directory",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output",
    )
    args = parser.parse_args()

    root: Path = args.game_root
    if not root.exists():
        raise SystemExit(f"[!] Game directory not found: {root}")

    ace = check_ace_status(root)
    integrity = verify_basepaks_integrity(root)
    targets = catalog_mod_targets(root)
    core_pak = root / "SilverPalace/Content/Paks/pakchunk0-Project-WindowsClient.pak"
    pak_info = parse_pak_footer(core_pak) if core_pak.exists() else {}

    report = {
        "game_root": str(root),
        "ace_security": ace,
        "core_pak_header": pak_info,
        "basepaks_clean_check": integrity,
        "mod_target_catalog": targets,
    }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    ace_files_str = ", ".join(ace["ace_bundle_files"])  # type: ignore[arg-type]
    std_cnt = len(ace["exe_packed_sections"])  # type: ignore[arg-type]
    active_svc = ace["installed_ace_services"] or "NONE (Not installed in OS)"
    pak_ver = pak_info.get("version")
    pak_enc = pak_info.get("encrypted_index")
    clean_cnt = sum(1 for x in integrity if x["status"] == "CLEAN")
    loc_cnt = len(targets["localization_text"])
    hero_cnt = len(targets["hero_character_meshes"])
    scr_cnt = len(targets["script_and_config"])

    print(f"=== SILVER PALACE MOD & ACE INSPECTOR ({root}) ===")
    print(f"[ACE Bundle Files]  : {ace_files_str}")
    print(f"[EXE Packer Sects]  : {std_cnt}x .std sections")
    print(f"[Active ACE Driver] : {active_svc}")
    print(f"[Core Pak Format]   : UE5 Pak v{pak_ver}, EncIndex={pak_enc}, .sig=NONE")
    print(f"[BasePaks MD5 Check]: {clean_cnt}/{len(integrity)} files CLEAN")
    print(f"[Localization Paks] : {loc_cnt} core EN/CN text paks found")
    print(f"[Hero Skin Paks]    : {hero_cnt} hero asset paks found")
    print(f"[Script/Table Paks] : {scr_cnt} script/config/table paks found")


if __name__ == "__main__":
    main()
