"""CI verification and GitHub Release ZIP packager for SilverPalace-VietHoa."""

from __future__ import annotations

import argparse
import hashlib
import json
import py_compile
import subprocess
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"
TOOLS_DIR = REPO_ROOT / "tools"
MOD_DIR = DIST_DIR / "SpLocalContent"
PAK_NAME = "pakchunk999-VietHoa_999_P.pak"
PAK_PATH = MOD_DIR / "Content/Paks/WindowsClient" / PAK_NAME
UPLUGIN_PATH = MOD_DIR / "SpLocalContent.uplugin"
MANIFEST_PATH = DIST_DIR / "viethoa_manifest.json"
PAK_TOOL = TOOLS_DIR / "sp_pak_tool.exe"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_repo() -> dict[str, object]:
    print("=== 1. PYTHON SYNTAX CHECK ===")
    py_files = [REPO_ROOT / "launcher.py"] + sorted(
        (REPO_ROOT / "scripts").glob("*.py")
    )
    for pf in py_files:
        py_compile.compile(str(pf), doraise=True)
        print(f"  [PY OK] {pf.relative_to(REPO_ROOT)}")

    print("\n=== 2. UPLUGIN & MANIFEST CHECK ===")
    uplugin = json.loads(UPLUGIN_PATH.read_text(encoding="utf-8"))
    if not uplugin.get("CanContainContent") or not uplugin.get("EnabledByDefault"):
        raise RuntimeError("Invalid SpLocalContent.uplugin flags!")
    print(f"  [UPLUGIN OK] {uplugin.get('FriendlyName')} v{uplugin.get('VersionName')}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    actual_sha = sha256_file(PAK_PATH)
    expected_sha = str(manifest.get("pak_sha256", "")).lower()
    if actual_sha.lower() != expected_sha:
        raise RuntimeError(
            f"Manifest SHA256 mismatch! actual={actual_sha} expected={expected_sha}"
        )
    print(f"  [SHA256 OK] {actual_sha}")

    print("\n=== 3. UE5 PAK V11 STRUCTURE CHECK (sp_pak_tool) ===")
    if not PAK_TOOL.exists():
        raise RuntimeError(f"sp_pak_tool.exe missing at {PAK_TOOL}")
    res = subprocess.run(  # noqa: S603
        [str(PAK_TOOL), "verify", str(PAK_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"sp_pak_tool verify failed: {res.stderr.strip()}")
    print(res.stdout.strip())
    if "files=13" not in res.stdout:
        raise RuntimeError("Expected 13 .data files inside pak!")

    return manifest


def add_path_to_zip(zf: zipfile.ZipFile, src: Path, arc_prefix: str) -> int:
    count = 0
    if src.is_file():
        zf.write(src, f"{arc_prefix}/{src.name}" if arc_prefix else src.name)
        return 1
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or p.suffix in {".pyc", ".tmp", ".log"}:
            continue
        rel = p.relative_to(src).as_posix()
        arc = f"{arc_prefix}/{rel}" if arc_prefix else rel
        zf.write(p, arc)
        count += 1
    return count


def build_release_assets(
    tag: str, out_dir: Path, manifest: dict[str, object]
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    full_zip = out_dir / f"SilverPalace-VietHoa-Full-{tag}.zip"
    mod_zip = out_dir / f"SilverPalace-VietHoa-ModOnly-{tag}.zip"

    full_prefix = f"SilverPalace-VietHoa-{tag}"
    with zipfile.ZipFile(full_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fname in (
            "Mo_Mini_Launcher.bat",
            "CaiDat_VietHoa.bat",
            "GoBo_VietHoa.bat",
            "launcher.py",
            "requirements.txt",
            "README.md",
        ):
            add_path_to_zip(zf, REPO_ROOT / fname, full_prefix)
        add_path_to_zip(zf, REPO_ROOT / "dist", f"{full_prefix}/dist")
        add_path_to_zip(zf, REPO_ROOT / "scripts", f"{full_prefix}/scripts")
        add_path_to_zip(zf, REPO_ROOT / "docs", f"{full_prefix}/docs")
        add_path_to_zip(zf, PAK_TOOL, f"{full_prefix}/tools")

    with zipfile.ZipFile(mod_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        add_path_to_zip(zf, MOD_DIR, "SpLocalContent")

    pak_sha = sha256_file(PAK_PATH)
    full_sha = sha256_file(full_zip)
    mod_sha = sha256_file(mod_zip)

    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text(
        f"{full_sha}  {full_zip.name}\n"
        f"{mod_sha}  {mod_zip.name}\n"
        f"{pak_sha}  {PAK_NAME}\n",
        encoding="utf-8",
    )

    rows_vi = int(manifest.get("rows_vietnamese", 0))
    files_cnt = int(manifest.get("packed_data_files", 0))
    uniq = manifest.get("unique_stats", {})
    uniq_cnt = int(uniq.get("translated_valid", 0)) if isinstance(uniq, dict) else 0
    pak_mb = int(manifest.get("pak_size", 0)) / 1048576

    notes_lines = [
        f"# Silver Palace — Bản Việt Hóa {tag} (UE 5.4 PC Global)",
        "",
        "## Thông tin bản phát hành",
        (
            f"- **Độ phủ bản dịch:** `100%` (**{uniq_cnt:,}** chuỗi duy nhất / "
            f"**{rows_vi:,}** dòng tiếng Việt / **{files_cnt}** gói `.data`: "
            "Startup + Core UI/Kỹ năng/Vật phẩm/Manh mối + 11 chương cốt truyện)."
        ),
        (
            "- **Font tiếng Việt:** Dùng 100% font gốc của game "
            "(`134/134` ký tự có dấu tiếng Việt, không lỗi ô vuông)."
        ),
        (
            f"- **Đóng gói:** Chuẩn UE5 Pak v11 (`SpLocalContent`, `{pak_mb:.2f} MB`), "
            "không sửa `BaseResource` hay `PersistentDownloadDir`."
        ),
        (
            "- **Công cụ `sp_pak_tool.exe`:** Biên dịch trực tiếp từ mã nguồn Rust "
            "trên GitHub Actions."
        ),
        "",
        "## Tải file nào?",
        (
            f"1. **`{full_zip.name}` (Khuyên dùng):** Kèm **Mini Launcher (PyQt6)**, "
            "file `.bat` cài/gỡ 1 chạm, kiểm tra **Anti-Ban Pre-Login**, dọn telemetry "
            "và chuyển **DX12/DX11**. Giải nén rồi chạy **`Mo_Mini_Launcher.bat`** "
            "(hoặc **`CaiDat_VietHoa.bat`**)."
        ),
        (
            f"2. **`{mod_zip.name}` (Chỉ gói Mod):** Giải nén thư mục "
            "`SpLocalContent` trực tiếp vào `<Thư mục game>\\SilverPalace\\Mods\\`."
        ),
        "",
        (
            "> **Lưu ý:** Trong cài đặt game hãy giữ **Text Language = English** để "
            "hiển thị Tiếng Việt. Nhớ gỡ mod bằng `GoBo_VietHoa.bat` trước các đợt "
            "cập nhật lớn của game."
        ),
        "",
        "## SHA-256 Checksums",
        "```text",
        f"{full_sha}  {full_zip.name}",
        f"{mod_sha}  {mod_zip.name}",
        f"{pak_sha}  {PAK_NAME}",
        "```",
        "",
    ]
    (out_dir / "release_notes.md").write_text(
        "\n".join(notes_lines), encoding="utf-8"
    )
    print("\n=== 4. RELEASE ASSETS BUILT ===")
    print(
        f"  {full_zip.name:44s} ({full_zip.stat().st_size:,}B) "
        f"SHA256={full_sha[:16]}"
    )
    print(
        f"  {mod_zip.name:44s} ({mod_zip.stat().st_size:,}B) "
        f"SHA256={mod_sha[:16]}"
    )
    print(f"  {sums_path.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CI Verify & Release Packager")
    parser.add_argument("--package-tag", type=str, default=None)
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "release_out")
    args = parser.parse_args()

    manifest = verify_repo()
    if args.package_tag:
        build_release_assets(args.package_tag, args.out_dir, manifest)


if __name__ == "__main__":
    main()
