"""Silver Palace UE5 Pak v11 & IoStore Header Probe (100% Read-Only Offline).

Extracts exact container format parameters needed to build ACE-safe native
`_P.pak` / IoStore mods without injecting any DLLs or touching process memory:
- Pak Version, Encryption Key GUID, EncryptedIndex, FrozenIndex, Compression
- IoStore `global.utoc` / `.utoc` version, encryption flag, compression methods
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

DEFAULT_GAME_ROOT = Path(
    r"E:\SilverPalace\SilverPalaceGamesGlobal\Silver Palace"
)
PAK_MAGIC = 0x5A6F12E1
UTOC_MAGIC = b"-==--==--==--==-"


def probe_pak_v11(pak_path: Path) -> dict[str, object]:
    size = pak_path.stat().st_size
    read_sz = min(size, 512)
    with pak_path.open("rb") as f:
        f.seek(size - read_sz)
        tail = f.read(read_sz)

    # UE5 Pak v11 footer layout (221 bytes total):
    # [0..16]   EncryptionKeyGuid (FGuid, 16B)
    # [16]      bEncryptedIndex (uint8, 1B)
    # [17..21]  Magic (0x5A6F12E1, 4B)
    # [21..25]  Version (int32, 4B)
    # [25..33]  IndexOffset (int64, 8B)
    # [33..41]  IndexSize (int64, 8B)
    # [41..61]  IndexHash (FSHAHash, 20B)
    # [61]      bIndexIsFrozen (uint8, 1B) -- or 5 compression names * 32B (160B)
    magic_bytes = struct.pack("<I", PAK_MAGIC)
    m_off = tail.rfind(magic_bytes)
    if m_off < 17:
        return {"file": pak_path.name, "valid": False}

    footer_start = m_off - 17
    guid_bytes = tail[footer_start : footer_start + 16]
    g_a, g_b, g_c, g_d = struct.unpack("<IIII", guid_bytes)
    guid_str = f"{g_a:08X}-{g_b:08X}-{g_c:08X}-{g_d:08X}"
    b_enc_index = bool(tail[footer_start + 16])
    version, idx_off, idx_sz = struct.unpack_from("<IQQ", tail, m_off + 4)
    idx_sha1 = tail[m_off + 24 : m_off + 44].hex()

    comp_methods: list[str] = []
    comp_base = m_off + 44
    # In v9..v11 without frozen byte, 5 * 32 = 160 bytes follow immediately
    # (17 + 4 + 4 + 8 + 8 + 20 + 160 = 221 bytes; magic from end = 204 bytes!)
    for i in range(5):
        s_off = comp_base + i * 32
        if s_off + 32 <= len(tail):
            cname = tail[s_off : s_off + 32].split(b"\x00", 1)[0].decode(
                "ascii", "ignore"
            )
            if cname:
                comp_methods.append(cname)

    # Read first 32 bytes of file to check if payload data blocks are also encrypted
    with pak_path.open("rb") as f:
        head64 = f.read(64)

    return {
        "file": pak_path.name,
        "size": size,
        "footer_bytes": len(tail) - footer_start,
        "pak_version": version,
        "encryption_key_guid": guid_str,
        "encrypted_index": b_enc_index,
        "compression_methods": comp_methods,
        "index_offset": idx_off,
        "index_size": idx_sz,
        "index_sha1": idx_sha1,
        "head16_hex": head64[:16].hex(),
    }


def probe_utoc(utoc_path: Path) -> dict[str, object]:
    raw = utoc_path.read_bytes()[:256]
    if raw[:16] != UTOC_MAGIC:
        return {"file": utoc_path.name, "valid": False}
    version = raw[16]
    hdr_size = struct.unpack_from("<I", raw, 20)[0]
    entry_cnt = struct.unpack_from("<I", raw, 24)[0]
    comp_block_cnt = struct.unpack_from("<I", raw, 28)[0]
    comp_block_sz = struct.unpack_from("<I", raw, 32)[0]
    # UE 5.4 IoStore Toc v7 header: DirectoryIndexSize (uint32) shifts GUID to +64
    partition_cnt = struct.unpack_from("<I", raw, 48)[0]
    container_id = struct.unpack_from("<Q", raw, 52)[0]
    g_a, g_b, g_c, g_d = struct.unpack_from("<IIII", raw, 64)
    guid_str = f"{g_a:08X}-{g_b:08X}-{g_c:08X}-{g_d:08X}"
    flags = raw[80]

    full_utoc = utoc_path.read_bytes()
    comp_names = [
        alg
        for alg in ("Oodle", "Zlib", "Gzip", "LZ4")
        if alg.encode("ascii") + b"\x00" in full_utoc
    ]

    return {
        "file": utoc_path.name,
        "utoc_version": version,
        "header_size": hdr_size,
        "toc_entry_count": entry_cnt,
        "compressed_blocks": comp_block_cnt,
        "block_size": comp_block_sz,
        "partition_count": partition_cnt,
        "container_id": f"0x{container_id:016X}",
        "container_flags": f"0x{flags:02X}",
        "is_compressed": bool(flags & 0x01),
        "is_encrypted": bool(flags & 0x02),
        "is_signed": bool(flags & 0x04),
        "is_indexed": bool(flags & 0x08),
        "encryption_key_guid": guid_str,
        "compression_methods": comp_names,
    }


def main() -> None:
    root = DEFAULT_GAME_ROOT
    samples = [
        root / "SilverPalace/Content/Paks/pakchunk0-Project-WindowsClient.pak",
        root / "SilverPalace/Content/Paks/pakchunk0_ScriptRelease-WindowsClient.pak",
        root
        / "SilverPalace/Saved/PersistentDownloadDir/Paks/Text-1.0.1.14-001"
        / "pakchunk81-EnglishText-WindowsClient.pak",
        root
        / "SilverPalace/Saved/PersistentDownloadDir/Paks/Normal-1.0.0.1-020"
        / "pakchunk19F-ArtResCharResHeroSplit01-WindowsClient.pak",
    ]
    utocs = [
        root / "SilverPalace/Content/Paks/global.utoc",
        root / "SilverPalace/Content/Paks/pakchunk0-Project-WindowsClient.utoc",
        root
        / "SilverPalace/Saved/PersistentDownloadDir/Paks/Normal-1.0.0.1-020"
        / "pakchunk19F-ArtResCharResHeroSplit01-WindowsClient.utoc",
    ]

    out = {
        "paks": [probe_pak_v11(p) for p in samples if p.exists()],
        "utocs": [probe_utoc(u) for u in utocs if u.exists()],
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
