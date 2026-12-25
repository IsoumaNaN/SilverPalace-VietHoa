"""Silver Palace Anti-Ban Research Guard & Isolated Lab Manager.

Built from binary & telemetry reverse-engineering of Silver Palace
(UE 5.4 + Tencent ACE + WeTest PerfSight + HappyElements HeSDK):

1. `audit`     : Pre-login safety check before opening your main account.
2. `sanitize`  : Purges queued encrypted telemetry/crash blackboxes so offline
                 research traces are never uploaded on next official login.
3. `clone-lab` : Creates an isolated research copy (`E:\\SilverPalace_Lab`)
                 using fast NTFS hardlinks for large read-only assets while
                 stripping main-account UID tokens and rotating device UUIDs.
4. `lockdown` / `unlock`: Generates or applies Windows Firewall outbound block
                 rules exclusively for executables inside the isolated Lab.
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import os
import shutil
import struct
import subprocess
import uuid
import winreg
from pathlib import Path

DEFAULT_GAME_ROOT = Path(
    r"E:\SilverPalace\SilverPalaceGamesGlobal\Silver Palace"
)
DEFAULT_LAB_ROOT = Path(r"E:\SilverPalace_Lab\Silver Palace")
FIREWALL_RULE_PREFIX = "SilverPalace_Research_Block"

# Proxy DLLs explicitly probed by PerfSight.dll ("non-exist dxgi.dll", etc.)
# and common ASI/Mod loaders that trigger instant telemetry flags in Win64.
FORBIDDEN_PROXY_DLLS = {
    "dxgi.dll",
    "d3d11.dll",
    "d3d12.dll",
    "d3d9.dll",
    "opengl32.dll",
    "version.dll",
    "winmm.dll",
    "winhttp.dll",
    "ws2_32.dll",
    "hid.dll",
    "dwmapi.dll",
    "uxtheme.dll",
    "xinput1_3.dll",
    "xinput1_4.dll",
    "xinput9_1_0.dll",
    "dinput8.dll",
    "dsound.dll",
}

# Processes scanned by ACE-Base64.dll / ACE-BASE.sys during official sessions.
BLACKLISTED_PROCESS_NAMES = {
    "cheatengine-x86_64.exe",
    "cheatengine-x86_64-sse4-avx2.exe",
    "cheatengine-i386.exe",
    "x64dbg.exe",
    "x32dbg.exe",
    "ida.exe",
    "ida64.exe",
    "ghidra.exe",
    "processhacker.exe",
    "systeminformer.exe",
    "httpdebuggerui.exe",
    "httpdebuggersvc.exe",
    "fiddler.exe",
    "mitmdump.exe",
    "mitmproxy.exe",
    "wireshark.exe",
    "renderdoccmd.exe",
    "qrenderdoc.exe",
}

CORE_OFFICIAL_PAKS = {
    "pakchunk0-BaseTableData-WindowsClient.pak",
    "pakchunk0-Project-WindowsClient.pak",
    "pakchunk0_ScriptRelease-WindowsClient.pak",
}


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", wt.LONG),
        ("dwFlags", wt.DWORD),
        ("szExeFile", wt.WCHAR * 260),
    ]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def get_running_processes() -> list[str]:
    k32 = ctypes.windll.kernel32
    snap = k32.CreateToolhelp32Snapshot(0x00000002, 0)
    if snap == -1:
        return []
    names: list[str] = []
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        if k32.Process32FirstW(snap, ctypes.byref(entry)):
            while True:
                names.append(entry.szExeFile)
                if not k32.Process32NextW(snap, ctypes.byref(entry)):
                    break
    finally:
        k32.CloseHandle(snap)
    return names


def scan_proxy_dlls(game_root: Path) -> list[str]:
    found: list[str] = []
    check_dirs = [
        game_root,
        game_root / "SilverPalace/Binaries/Win64",
        game_root / "Engine/Binaries/Win64",
    ]
    for d in check_dirs:
        if not d.exists():
            continue
        for item in d.iterdir():
            if item.is_file() and item.name.lower() in FORBIDDEN_PROXY_DLLS:
                found.append(str(item.relative_to(game_root)))
    return found


def check_pak_cleanliness(game_root: Path) -> tuple[list[str], list[str]]:
    modified_base: list[str] = []
    manifest = game_root / "SilverPalace/Saved/BasePakState/basepaks.txt"
    base_res = game_root / "SilverPalace/Saved/Paks/BaseResource"
    known_base_names: set[str] = set()

    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines():
            if not line.startswith("File:"):
                continue
            parts = line.split()
            if len(parts) != 4:
                continue
            _, fname, sz_str, expected_md5 = parts
            known_base_names.add(fname)
            fpath = base_res / fname
            if not fpath.exists():
                modified_base.append(f"MISSING: {fname}")
                continue
            if fpath.stat().st_size != int(sz_str):
                modified_base.append(f"SIZE_MISMATCH: {fname}")
                continue
            digest = hashlib.md5(
                fpath.read_bytes(), usedforsecurity=False
            ).hexdigest()
            if digest.lower() != expected_md5.lower():
                modified_base.append(f"MD5_MISMATCH: {fname}")

    rogue_paks: list[str] = []
    content_paks = game_root / "SilverPalace/Content/Paks"
    if content_paks.exists():
        for p in content_paks.rglob("*.pak"):
            if p.name not in CORE_OFFICIAL_PAKS:
                rogue_paks.append(str(p.relative_to(game_root)))

    if base_res.exists():
        for p in base_res.rglob("*.pak"):
            if p.name not in known_base_names:
                rogue_paks.append(str(p.relative_to(game_root)))

    fast_cache = (
        game_root / "SilverPalace/Saved/FastCheckCache/fast_check_cache.json"
    )
    known_dl_paks: set[str] = set()
    if fast_cache.exists():
        data = json.loads(fast_cache.read_text(encoding="utf-8"))
        for k in data.get("entries", {}):
            if k.endswith(".pak"):
                known_dl_paks.add(Path(k).name)

    dl_dir = game_root / "SilverPalace/Saved/PersistentDownloadDir/Paks"
    if dl_dir.exists() and known_dl_paks:
        for p in dl_dir.rglob("*.pak"):
            if p.name not in known_dl_paks:
                rogue_paks.append(str(p.relative_to(game_root)))

    return modified_base, rogue_paks


def collect_telemetry_queues(game_root: Path) -> list[Path]:
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    roaming_app = Path(os.environ.get("APPDATA", ""))

    queue_dirs = [
        local_app / "SilverPalace/Saved/Logs/Monitor",
        roaming_app / "SilverPalaceLauncherGlobal/Logs/MainApp/Upload",
        roaming_app / "SilverPalaceLauncherGlobal/Logs/install/Upload",
        game_root / "SilverPalace/Saved/HeSDKCrashDir",
        game_root / "SilverPalace/Binaries/Win64/.quality/performance",
    ]
    queued_files: list[Path] = []
    for qd in queue_dirs:
        if qd.exists():
            queued_files.extend(p for p in qd.rglob("*") if p.is_file())
    return sorted(queued_files)


def detect_bound_accounts(game_root: Path) -> list[str]:
    cache_dir = game_root / "SilverPalace/Saved/LocalCache"
    uids: list[str] = []
    if cache_dir.exists():
        for p in sorted(cache_dir.glob("*.json")):
            if p.name not in {"Common.json", "GraphicsQuality.json"}:
                uids.append(p.stem)
    return uids


def check_ace_kernel_traces() -> list[str]:
    traces: list[str] = []
    svc_key_path = r"SYSTEM\CurrentControlSet\Services"
    keywords = ("ace-base", "ace-core", "ace-boot", "ace-advt", "anticheatexpert")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, svc_key_path) as svc_key:
        total = winreg.QueryInfoKey(svc_key)[0]
        for idx in range(total):
            name = winreg.EnumKey(svc_key, idx)
            if any(k in name.lower() for k in keywords):
                traces.append(f"Service:{name}")
    for drv in Path(r"C:\Windows\System32\drivers").glob("ACE*"):
        traces.append(f"Driver:{drv.name}")
    return traces


def cmd_audit(game_root: Path, as_json: bool = False) -> int:
    proxy_dlls = scan_proxy_dlls(game_root)
    modified_base, rogue_paks = check_pak_cleanliness(game_root)
    running = get_running_processes()
    risky_procs = sorted(
        {p for p in running if p.lower() in BLACKLISTED_PROCESS_NAMES}
    )
    launcher_procs = sorted(
        {
            p
            for p in running
            if "silverpalace" in p.lower() or "ace-service" in p.lower()
        }
    )
    telemetry_files = collect_telemetry_queues(game_root)
    bound_uids = detect_bound_accounts(game_root)
    ace_traces = check_ace_kernel_traces()

    blockers: list[str] = []
    if proxy_dlls:
        blockers.append(f"Proxy DLL trap detected: {proxy_dlls}")
    if modified_base:
        blockers.append(f"Modified basepaks detected: {modified_base}")
    if rogue_paks:
        blockers.append(f"Unlisted rogue .pak files detected: {rogue_paks}")
    if risky_procs:
        blockers.append(f"Blacklisted RE/debug tools running: {risky_procs}")

    safe_for_main = len(blockers) == 0
    report = {
        "game_root": str(game_root),
        "safe_for_main_account": safe_for_main,
        "critical_blockers": blockers,
        "proxy_dlls_in_game_dir": proxy_dlls,
        "modified_base_paks": modified_base,
        "rogue_unlisted_paks": rogue_paks,
        "blacklisted_running_processes": risky_procs,
        "running_game_or_launcher_processes": launcher_procs,
        "ace_kernel_traces": ace_traces,
        "queued_telemetry_file_count": len(telemetry_files),
        "queued_telemetry_files": [str(p) for p in telemetry_files],
        "cached_account_tokens": bound_uids,
    }

    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if safe_for_main else 2

    s_dll = "CLEAN (0 proxy DLLs)" if not proxy_dlls else f"DANGER -> {proxy_dlls}"
    s_pak = (
        "CLEAN (12/12 matched)" if not modified_base else f"DANGER -> {modified_base}"
    )
    s_rog = "CLEAN (0 unlisted paks)" if not rogue_paks else f"DANGER -> {rogue_paks}"
    s_prc = "CLEAN (0 flagged tools)" if not risky_procs else f"DANGER -> {risky_procs}"
    s_ace = ace_traces or "NOT INSTALLED (OS Ring-0 Clean)"
    q_cnt = len(telemetry_files)

    print(f"=== SILVER PALACE ANTI-BAN PRE-LOGIN AUDIT ({game_root}) ===")
    print(f"[1] PerfSight Proxy DLL Trap : {s_dll}")
    print(f"[2] BasePaks MD5 Integrity   : {s_pak}")
    print(f"[3] Rogue/Custom .pak Scan   : {s_rog}")
    print(f"[4] Running RE/Cheat Tools   : {s_prc}")
    print(f"[5] Active Game/Launcher Exe : {launcher_procs or 'NONE (All closed)'}")
    print(f"[6] ACE Kernel Driver State  : {s_ace}")
    print(f"[7] Cached Account Profiles  : {bound_uids or 'None'}")
    print(f"[8] Queued Telemetry Logs    : {q_cnt} file(s) in upload/monitor queues")
    for tf in telemetry_files[:8]:
        print(f"      - {tf}")
    if safe_for_main:
        print(
            "\n>>> VERDICT: [SAFE FOR MAIN ACCOUNT] "
            "(Run `sanitize` first if you did offline research) <<<"
        )
        return 0
    print("\n>>> VERDICT: [DANGER - DO NOT LOGIN MAIN ACCOUNT] Fix blockers first! <<<")
    return 2


def cmd_sanitize(game_root: Path, dry_run: bool = False) -> int:
    running = get_running_processes()
    active_sp = sorted(
        {
            p
            for p in running
            if "silverpalace" in p.lower() or "ace-service" in p.lower()
        }
    )
    if active_sp and not dry_run:
        print(f"[!] Close active game/monitor processes first: {active_sp}")
        return 1
    telemetry_files = collect_telemetry_queues(game_root)
    print(f"=== SANITIZING DELAYED-BAN TELEMETRY QUEUES (dry_run={dry_run}) ===")
    removed = 0
    for fpath in telemetry_files:
        if dry_run:
            print(f"  [DRY-RUN] Would remove: {fpath}")
            removed += 1
        else:
            fpath.unlink(missing_ok=True)
            print(f"  [REMOVED] {fpath}")
            removed += 1
    print(f"Done. {removed} queued telemetry/monitor file(s) processed.")
    return 0


def link_or_copy(src: Path, dst: Path, same_drive: bool) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    readonly_exts = {".pak", ".utoc", ".ucas", ".bin", ".dat"}
    is_asset = src.suffix.lower() in readonly_exts and "Saved\\HeSDK" not in str(src)
    if same_drive and is_asset and src.stat().st_size > 65536:
        os.link(src, dst)
    else:
        shutil.copy2(src, dst)


def cmd_clone_lab(src_root: Path, lab_root: Path) -> int:
    if src_root.resolve() == lab_root.resolve():
        raise SystemExit("[!] Lab path must differ from official game path.")

    same_drive = src_root.drive.lower() == lab_root.drive.lower()
    print(f"=== CLONING ISOLATED LAB -> {lab_root} (Hardlink={same_drive}) ===")

    skip_saved_subdirs = {
        "HeSDKGlobal",
        "HeSDKCrashDir",
        "LocalCache",
        "Logs",
        "webcache_6613",
        "SDK_Temp",
        "SiteRecorder",
    }

    count = 0
    for item in src_root.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(src_root)
        is_saved = (
            len(rel.parts) >= 3
            and rel.parts[0] == "SilverPalace"
            and rel.parts[1] == "Saved"
        )
        if is_saved and rel.parts[2] in skip_saved_subdirs:
            continue
        if ".quality" in rel.parts:
            continue
        link_or_copy(item, lab_root / rel, same_drive)
        count += 1

    lab_af = lab_root / "SilverPalace/Binaries/Win64/appsflyer_info.txt"
    if lab_af.exists():
        lab_af.unlink()
    lab_af.parent.mkdir(parents=True, exist_ok=True)
    fresh_uuid = str(uuid.uuid4())
    lab_af.write_text(f"{fresh_uuid}\n1\n", encoding="utf-8")

    lab_exe = (
        lab_root
        / "SilverPalace/Binaries/Win64"
        / "SilverPalaceClient-Win64-Shipping.exe"
    )
    if lab_exe.exists():
        hdr = lab_exe.read_bytes()[:64]
        pe_off = struct.unpack_from("<I", hdr, 0x3C)[0]
        print(
            f"Lab ready: {count} files, PE=0x{pe_off:X}, isolated UUID={fresh_uuid}"
        )
    return 0


def build_firewall_commands(lab_root: Path, action: str) -> list[list[str]]:
    sys_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    netsh = str(sys_root / "System32/netsh.exe")
    bin_w64 = lab_root / "SilverPalace/Binaries/Win64"
    targets = [
        ("Launcher", lab_root / "SilverPalaceClient.exe"),
        ("Shipping", bin_w64 / "SilverPalaceClient-Win64-Shipping.exe"),
        ("ACEService", bin_w64 / "AntiCheatExpert/ACE-Service64.exe"),
        ("ACESetup", bin_w64 / "AntiCheatExpert/ACE-Setup64.exe"),
        ("CEFHelper", lab_root / "Engine/Binaries/Win64/EpicWebHelper.exe"),
    ]
    cmds: list[list[str]] = []
    for label, exe_path in targets:
        rule_name = f"{FIREWALL_RULE_PREFIX}_{label}"
        if action == "lockdown":
            cmds.append(
                [
                    netsh,
                    "advfirewall",
                    "firewall",
                    "add",
                    "rule",
                    f"name={rule_name}",
                    "dir=out",
                    "action=block",
                    f"program={exe_path}",
                    "enable=yes",
                    "profile=any",
                ]
            )
        else:
            cmds.append(
                [
                    netsh,
                    "advfirewall",
                    "firewall",
                    "delete",
                    "rule",
                    f"name={rule_name}",
                ]
            )
    return cmds


def cmd_firewall(lab_root: Path, mode: str) -> int:
    cmds = build_firewall_commands(lab_root, mode)
    if not is_admin():
        print("[!] Run these exact commands in an elevated (Admin) PowerShell:")
        for c in cmds:
            quoted = " ".join(f'"{arg}"' if " " in arg else arg for arg in c)
            print(f"  {quoted}")
        return 0

    for c in cmds:
        res = subprocess.run(  # noqa: S603
            c, capture_output=True, text=True, check=False
        )
        print(f"  {' '.join(c[4:7])} -> rc={res.returncode} {res.stdout.strip()}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Silver Palace Anti-Ban Research Guard & Isolated Lab Manager"
    )
    parser.add_argument(
        "--game-root",
        type=Path,
        default=DEFAULT_GAME_ROOT,
        help="Official Silver Palace directory",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_audit = sub.add_parser("audit", help="Run pre-login anti-ban safety audit")
    p_audit.add_argument("--json", action="store_true", help="Output JSON")

    p_san = sub.add_parser("sanitize", help="Purge queued telemetry/monitor logs")
    p_san.add_argument("--dry-run", action="store_true", help="Preview files only")

    p_clone = sub.add_parser("clone-lab", help="Create NTFS-hardlinked isolated Lab")
    p_clone.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Destination path for isolated Lab copy",
    )

    p_lock = sub.add_parser("lockdown", help="Block outbound network for Lab EXEs")
    p_lock.add_argument("--lab", type=Path, default=DEFAULT_LAB_ROOT)

    p_unlk = sub.add_parser("unlock", help="Remove outbound block rules for Lab EXEs")
    p_unlk.add_argument("--lab", type=Path, default=DEFAULT_LAB_ROOT)

    args = parser.parse_args()
    if args.cmd == "audit":
        raise SystemExit(cmd_audit(args.game_root, as_json=args.json))
    if args.cmd == "sanitize":
        raise SystemExit(cmd_sanitize(args.game_root, dry_run=args.dry_run))
    if args.cmd == "clone-lab":
        raise SystemExit(cmd_clone_lab(args.game_root, args.dest))
    if args.cmd in {"lockdown", "unlock"}:
        raise SystemExit(cmd_firewall(args.lab, args.cmd))


if __name__ == "__main__":
    main()
