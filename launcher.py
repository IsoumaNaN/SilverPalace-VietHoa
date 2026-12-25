"""Silver Palace Viet Hoa Mini Launcher (PyQt6 Victorian-Noir UI).

Features:
- Auto-detects Silver Palace game directory & official launcher.
- 1-click Install / Uninstall Viet Hoa mod (SpLocalContent, SHA-256 verified).
- Verify UE5 Pak v11 structure and SHA-256 integrity.
- Live Anti-Ban Pre-Login Audit & Telemetry Log Sanitizer (sp_antiban_guard).
- DirectX 12 (Default) / DirectX 11 crash-fix Engine.ini switcher.
- 1-click Launch Silver Palace with automatic pre-flight safety check.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

from PyQt6.QtCore import QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

REPO_ROOT = Path(__file__).resolve().parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import build_and_install_viethoa as bvi  # noqa: E402
import sp_antiban_guard as guard  # noqa: E402

CONFIG_PATH = REPO_ROOT / "launcher_config.json"
OFFICIAL_LAUNCHER_CANDIDATES = [
    Path(r"C:\Program Files\SilverPalaceLauncherGlobal\Launcher.exe"),
    Path(r"C:\Program Files (x86)\SilverPalaceLauncherGlobal\Launcher.exe"),
    Path(r"E:\SilverPalace\SilverPalaceLauncherGlobal\Launcher.exe"),
]

STYLESHEET = """
QMainWindow, QWidget#root {
    background-color: #0C0F15;
    color: #E4E8F0;
    font-family: "Segoe UI", "Arial";
}
QFrame#headerCard {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #141A26, stop:0.65 #1A1F2E, stop:1 #221D18
    );
    border: 1px solid #2A3346;
    border-radius: 12px;
}
QFrame#panelCard {
    background-color: #131822;
    border: 1px solid #232C3D;
    border-radius: 10px;
}
QFrame#statTile {
    background-color: #161C28;
    border: 1px solid #263145;
    border-radius: 8px;
}
QLabel#titleLbl {
    color: #F3E5C0;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.6px;
}
QLabel#subtitleLbl {
    color: #93A1B8;
    font-size: 12px;
}
QLabel#sectionTitle {
    color: #D4AF6A;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.8px;
}
QLabel#tileKey {
    color: #8896AE;
    font-size: 11px;
    font-weight: 600;
}
QLabel#tileValOk {
    color: #4AD189;
    font-size: 13px;
    font-weight: 700;
}
QLabel#tileValWarn {
    color: #F0B45A;
    font-size: 13px;
    font-weight: 700;
}
QLabel#tileValBad {
    color: #F06A6A;
    font-size: 13px;
    font-weight: 700;
}
QLabel#tileValNeutral {
    color: #DCE3EE;
    font-size: 13px;
    font-weight: 700;
}
QLineEdit, QComboBox {
    background-color: #0E131B;
    color: #E4E8F0;
    border: 1px solid #2B364B;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}
QLineEdit:focus, QComboBox:focus {
    border: 1px solid #D4AF6A;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QPushButton {
    background-color: #1D2535;
    color: #E4E8F0;
    border: 1px solid #303D54;
    border-radius: 7px;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #263147;
    border-color: #495D80;
}
QPushButton:pressed {
    background-color: #171E2C;
}
QPushButton:disabled {
    background-color: #131822;
    color: #5C677A;
    border-color: #1F2634;
}
QPushButton#playBtn {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #C59B49, stop:1 #E0BF75
    );
    color: #111318;
    border: 1px solid #F1D79A;
    border-radius: 9px;
    padding: 13px 20px;
    font-size: 15px;
    font-weight: 800;
    letter-spacing: 0.5px;
}
QPushButton#playBtn:hover {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #D4AA56, stop:1 #EDD08B
    );
}
QPushButton#playBtn:disabled {
    background: #2C2922;
    color: #7D7563;
    border-color: #3C372B;
}
QPushButton#installBtn {
    background-color: #1A3A2D;
    color: #7BF0B1;
    border: 1px solid #2D6A50;
}
QPushButton#installBtn:hover {
    background-color: #214B3A;
}
QPushButton#dangerBtn {
    background-color: #361C22;
    color: #F69494;
    border: 1px solid #63303B;
}
QPushButton#dangerBtn:hover {
    background-color: #48232B;
}
QPushButton#miniBtn {
    padding: 4px 12px;
    font-size: 11.5px;
}
QRadioButton {
    color: #CFD7E6;
    font-size: 12px;
    spacing: 6px;
}
QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 7px;
    border: 1px solid #4A5A75;
    background: #0E131B;
}
QRadioButton::indicator:checked {
    border: 2px solid #D4AF6A;
    background: #D4AF6A;
}
QPlainTextEdit#logBox {
    background-color: #090C11;
    color: #A8B6CC;
    border: 1px solid #1E2635;
    border-radius: 7px;
    font-family: "Consolas", "Cascadia Code", monospace;
    font-size: 11px;
    padding: 6px;
}
"""


def find_official_launcher() -> Path | None:
    for cand in OFFICIAL_LAUNCHER_CANDIDATES:
        if cand.exists():
            return cand
    return None


def read_dx_mode(game_root: Path) -> str:
    ini_path = game_root / "SilverPalace/Saved/Config/WindowsClient/Engine.ini"
    if not ini_path.exists():
        return "DX12"
    txt = ini_path.read_text(encoding="utf-8", errors="replace")
    if "DefaultGraphicsRHI=DefaultGraphicsRHI_DX11" in txt:
        return "DX11"
    return "DX12"


def write_dx_mode(game_root: Path, mode: str) -> str:
    ini_path = game_root / "SilverPalace/Saved/Config/WindowsClient/Engine.ini"
    ini_path.parent.mkdir(parents=True, exist_ok=True)
    lines = (
        ini_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if ini_path.exists()
        else []
    )
    sec_hdr = "[/Script/WindowsTargetPlatform.WindowsTargetSettings]"
    rhi_line = "DefaultGraphicsRHI=DefaultGraphicsRHI_DX11"

    cleaned: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == sec_hdr:
            # Keep other keys in this section if any, strip DefaultGraphicsRHI
            block: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("["):
                if not lines[i].strip().startswith("DefaultGraphicsRHI="):
                    block.append(lines[i])
                i += 1
            if any(b.strip() for b in block):
                cleaned.append(sec_hdr)
                cleaned.extend(block)
            continue
        cleaned.append(lines[i])
        i += 1

    while cleaned and not cleaned[-1].strip():
        cleaned.pop()

    if mode == "DX11":
        if cleaned:
            cleaned.append("")
        cleaned.append(sec_hdr)
        cleaned.append(rhi_line)

    ini_path.write_text("\n".join(cleaned) + "\n", encoding="utf-8")
    return f"Đã chuyển cấu hình đồ họa Engine.ini sang {mode}."


def is_game_running() -> list[str]:
    procs = guard.get_running_processes()
    return sorted(
        {
            p
            for p in procs
            if "silverpalaceclient" in p.lower()
        }
    )


class WorkerThread(QThread):
    finished_sig = pyqtSignal(bool, str)

    def __init__(self, fn) -> None:
        super().__init__()
        self._fn = fn

    def run(self) -> None:
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                ret = self._fn()
            out = buf.getvalue().strip()
            if isinstance(ret, str) and ret:
                out = f"{out}\n{ret}".strip() if out else ret
            ok = ret in (None, 0, True) or isinstance(ret, str)
            self.finished_sig.emit(ok, out or "Hoàn tất.")
        except Exception as exc:  # noqa: BLE001
            out = buf.getvalue().strip()
            msg = f"{out}\n[LỖI] {exc}".strip()
            self.finished_sig.emit(False, msg)


class MiniLauncherWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Silver Palace — Việt Hóa Mini Launcher")
        self.setMinimumSize(760, 620)
        self.resize(800, 660)
        self.worker: WorkerThread | None = None
        self.game_root = self._load_saved_game_root()
        self.official_launcher = find_official_launcher()
        self._build_ui()
        self.refresh_status()

        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self._poll_game_state)
        self.poll_timer.start(4000)

    def _load_saved_game_root(self) -> Path:
        if CONFIG_PATH.exists():
            try:
                cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                p = Path(str(cfg.get("game_root", "")))
                if bvi.is_valid_game_root(p):
                    return p
            except (OSError, json.JSONDecodeError) as exc:
                print(f"[WARN] launcher_config.json unreadable: {exc}", file=sys.stderr)
        return bvi.detect_game_root()

    def _save_config(self) -> None:
        data = {
            "game_root": str(self.game_root),
            "launch_mode": self.launch_combo.currentIndex(),
        }
        try:
            CONFIG_PATH.write_text(
                json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        except OSError as exc:
            self.append_log(f"[WARN] Không lưu được cấu hình: {exc}")

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main = QVBoxLayout(root)
        main.setContentsMargins(18, 16, 18, 16)
        main.setSpacing(12)

        # 1. Header Card
        header = QFrame()
        header.setObjectName("headerCard")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(18, 14, 18, 14)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        t_lbl = QLabel("SILVER PALACE  ·  VIỆT HÓA MINI LAUNCHER")
        t_lbl.setObjectName("titleLbl")
        s_lbl = QLabel(
            "UE 5.4 PC Global  |  100% Text (48.297 chuỗi / 13 gói)"
            "  |  SpLocalContent"
        )
        s_lbl.setObjectName("subtitleLbl")
        title_col.addWidget(t_lbl)
        title_col.addWidget(s_lbl)
        h_lay.addLayout(title_col, 1)

        self.refresh_btn = QPushButton("↻ Làm Mới")
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.clicked.connect(self.refresh_status)
        h_lay.addWidget(self.refresh_btn)
        main.addWidget(header)

        # 2. Game Path Picker
        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        p_lbl = QLabel("Thư mục game:")
        p_lbl.setStyleSheet("color: #9BA8BE; font-weight: 600;")
        self.path_edit = QLineEdit(str(self.game_root))
        self.path_edit.setReadOnly(True)
        browse_btn = QPushButton("Chọn thư mục...")
        browse_btn.clicked.connect(self.on_browse_game_root)
        path_row.addWidget(p_lbl)
        path_row.addWidget(self.path_edit, 1)
        path_row.addWidget(browse_btn)
        main.addLayout(path_row)

        # 3. Four Live Status Tiles
        tiles_grid = QGridLayout()
        tiles_grid.setSpacing(10)
        self.tile_mod = self._make_stat_tile("TRẠNG THÁI VIỆT HÓA", "...")
        self.tile_pak = self._make_stat_tile("GÓI MOD .PAK", "...")
        self.tile_ace = self._make_stat_tile("ANTI-BAN PRE-LOGIN", "...")
        self.tile_proc = self._make_stat_tile("TIẾN TRÌNH GAME", "...")
        tiles_grid.addWidget(self.tile_mod[0], 0, 0)
        tiles_grid.addWidget(self.tile_pak[0], 0, 1)
        tiles_grid.addWidget(self.tile_ace[0], 0, 2)
        tiles_grid.addWidget(self.tile_proc[0], 0, 3)
        main.addLayout(tiles_grid)

        # 4. Primary Launch + Install Controls Panel
        ctrl_card = QFrame()
        ctrl_card.setObjectName("panelCard")
        ctrl_lay = QVBoxLayout(ctrl_card)
        ctrl_lay.setContentsMargins(16, 14, 16, 14)
        ctrl_lay.setSpacing(12)

        launch_row = QHBoxLayout()
        launch_row.setSpacing(10)
        self.play_btn = QPushButton("▶   VÀO GAME  (SILVER PALACE)")
        self.play_btn.setObjectName("playBtn")
        self.play_btn.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.play_btn.clicked.connect(self.on_launch_game)

        self.launch_combo = QComboBox()
        self.launch_combo.setFixedWidth(210)
        self.launch_combo.setFixedHeight(46)
        self.launch_combo.addItem("Client trực tiếp (.exe)")
        if self.official_launcher:
            self.launch_combo.addItem("Official Launcher")
        self.launch_combo.currentIndexChanged.connect(lambda _: self._save_config())

        launch_row.addWidget(self.play_btn, 1)
        launch_row.addWidget(self.launch_combo)
        ctrl_lay.addLayout(launch_row)

        mod_row = QHBoxLayout()
        mod_row.setSpacing(10)
        self.install_btn = QPushButton("✓  Cài Đặt Việt Hóa")
        self.install_btn.setObjectName("installBtn")
        self.install_btn.clicked.connect(self.on_install)

        self.uninstall_btn = QPushButton("✕  Gỡ Bỏ Việt Hóa")
        self.uninstall_btn.setObjectName("dangerBtn")
        self.uninstall_btn.clicked.connect(self.on_uninstall)

        self.audit_btn = QPushButton("🛡  Kiểm Tra Anti-Ban")
        self.audit_btn.clicked.connect(self.on_audit)

        self.sanitize_btn = QPushButton("🧹  Dọn Log Telemetry")
        self.sanitize_btn.clicked.connect(self.on_sanitize)

        mod_row.addWidget(self.install_btn, 1)
        mod_row.addWidget(self.uninstall_btn, 1)
        mod_row.addWidget(self.audit_btn, 1)
        mod_row.addWidget(self.sanitize_btn, 1)
        ctrl_lay.addLayout(mod_row)
        main.addWidget(ctrl_card)

        # 5. Settings Panel (Integrity Verify + DX11/DX12)
        opts_card = QFrame()
        opts_card.setObjectName("panelCard")
        opts_lay = QGridLayout(opts_card)
        opts_lay.setContentsMargins(16, 12, 16, 12)
        opts_lay.setHorizontalSpacing(18)
        opts_lay.setVerticalSpacing(8)

        lbl_pak = QLabel("TOÀN VẸN GÓI VIỆT HÓA (UE5 PAK V11)")
        lbl_pak.setObjectName("sectionTitle")
        lbl_dx = QLabel("ĐỒ HỌA (ENGINE.INI)")
        lbl_dx.setObjectName("sectionTitle")
        opts_lay.addWidget(lbl_pak, 0, 0, 1, 2)
        opts_lay.addWidget(lbl_dx, 0, 2, 1, 2)

        self.pak_info_lbl = QLabel(
            "13 gói .data · 54.991 dòng tiếng Việt · 2,71 MB"
        )
        self.pak_info_lbl.setStyleSheet("color: #B4C0D4; font-size: 12px;")
        self.verify_btn = QPushButton("✓ Kiểm Tra Toàn Vẹn Pak && SHA-256")
        self.verify_btn.clicked.connect(self.on_verify_pak)

        opts_lay.addWidget(self.pak_info_lbl, 1, 0, 1, 2)
        opts_lay.addWidget(self.verify_btn, 2, 0, 1, 2)

        self.rb_dx12 = QRadioButton("DX12 (Mặc định)")
        self.rb_dx11 = QRadioButton("Ép DX11 (Chống văng)")
        self.dx_grp = QButtonGroup(self)
        self.dx_grp.addButton(self.rb_dx12)
        self.dx_grp.addButton(self.rb_dx11)
        self.dx_btn = QPushButton("Lưu Cấu Hình DX")
        self.dx_btn.clicked.connect(self.on_apply_dx)

        dx_box = QHBoxLayout()
        dx_box.setSpacing(18)
        dx_box.addWidget(self.rb_dx12)
        dx_box.addWidget(self.rb_dx11)
        dx_box.addStretch(1)
        opts_lay.addLayout(dx_box, 1, 2, 1, 2)
        opts_lay.addWidget(self.dx_btn, 2, 2, 1, 2)
        main.addWidget(opts_card)

        # 6. Quick Links + Console Log
        link_row = QHBoxLayout()
        link_row.setSpacing(8)
        log_lbl = QLabel("NHẬT KÝ HOẠT ĐỘNG")
        log_lbl.setObjectName("sectionTitle")
        link_row.addWidget(log_lbl)
        link_row.addStretch(1)

        btn_open_game = QPushButton("Mở Thư Mục Game")
        btn_open_game.clicked.connect(lambda: self._open_path(self.game_root))
        btn_open_mods = QPushButton("Mở Thư Mục Mods")
        btn_open_mods.clicked.connect(
            lambda: self._open_path(self.game_root / "SilverPalace/Mods")
        )
        btn_glossary = QPushButton("Bảng Thuật Ngữ")
        btn_glossary.clicked.connect(
            lambda: self._open_path(REPO_ROOT / "docs/glossary.md")
        )
        for b in (btn_open_game, btn_open_mods, btn_glossary):
            b.setObjectName("miniBtn")
            b.setFixedHeight(32)
            link_row.addWidget(b)
        main.addLayout(link_row)

        self.log_box = QPlainTextEdit()
        self.log_box.setObjectName("logBox")
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(130)
        main.addWidget(self.log_box, 1)

        self.append_log(
            "Sẵn sàng. Lưu ý: Trong game hãy chọn Text Language = English "
            "để hiển thị bản Việt hóa."
        )

    def _make_stat_tile(self, key: str, val: str) -> tuple[QFrame, QLabel]:
        frame = QFrame()
        frame.setObjectName("statTile")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 9, 12, 9)
        lay.setSpacing(3)
        k_lbl = QLabel(key)
        k_lbl.setObjectName("tileKey")
        v_lbl = QLabel(val)
        v_lbl.setObjectName("tileValNeutral")
        lay.addWidget(k_lbl)
        lay.addWidget(v_lbl)
        return frame, v_lbl

    def _set_tile(self, lbl: QLabel, text: str, style_id: str) -> None:
        lbl.setText(text)
        lbl.setObjectName(style_id)
        lbl.style().unpolish(lbl)
        lbl.style().polish(lbl)

    def append_log(self, text: str) -> None:
        self.log_box.appendPlainText(text)
        sb = self.log_box.verticalScrollBar()
        if sb:
            sb.setValue(sb.maximum())

    def _set_busy(self, busy: bool) -> None:
        for btn in (
            self.play_btn,
            self.install_btn,
            self.uninstall_btn,
            self.audit_btn,
            self.sanitize_btn,
            self.verify_btn,
            self.dx_btn,
            self.refresh_btn,
        ):
            btn.setEnabled(not busy)

    def _run_async(self, label: str, fn) -> None:
        if self.worker and self.worker.isRunning():
            return
        self._set_busy(True)
        self.append_log(f"\n--- {label} ---")
        self.worker = WorkerThread(fn)
        self.worker.finished_sig.connect(self._on_worker_done)
        self.worker.start()

    def _on_worker_done(self, ok: bool, output: str) -> None:
        self.append_log(output)
        self._set_busy(False)
        self.refresh_status()
        if not ok:
            QMessageBox.warning(self, "Thông báo", output[:600])

    def _poll_game_state(self) -> None:
        active = is_game_running()
        if active:
            self._set_tile(self.tile_proc[1], "Đang chạy", "tileValWarn")
        else:
            self._set_tile(self.tile_proc[1], "Đang đóng", "tileValNeutral")

    def refresh_status(self) -> None:
        self.path_edit.setText(str(self.game_root))
        st = bvi.get_install_status(self.game_root)

        state = st["state"]
        if not st["game_root_valid"]:
            self._set_tile(self.tile_mod[1], "Sai thư mục game", "tileValBad")
        elif state == "INSTALLED_MATCH":
            self._set_tile(self.tile_mod[1], "Đã cài (100%)", "tileValOk")
        elif state == "OUTDATED":
            self._set_tile(self.tile_mod[1], "Cần cập nhật", "tileValWarn")
        elif state == "MISSING_UPLUGIN":
            self._set_tile(self.tile_mod[1], "Thiếu .uplugin", "tileValWarn")
        else:
            self._set_tile(self.tile_mod[1], "Chưa cài đặt", "tileValWarn")

        manifest = st.get("manifest", {})
        if st["dist_pak_exists"] and isinstance(manifest, dict):
            mb = int(manifest.get("pak_size", 0)) / 1048576
            self._set_tile(
                self.tile_pak[1], f"Pak v11 ({mb:.2f} MB)", "tileValOk"
            )
            rows_vi = int(manifest.get("rows_vietnamese", 0))
            files_cnt = int(manifest.get("packed_data_files", 0))
            self.pak_info_lbl.setText(
                f"{files_cnt} gói .data · {rows_vi:,} dòng tiếng Việt · {mb:.2f} MB"
            )
        else:
            self._set_tile(self.tile_pak[1], "Thiếu gói .pak", "tileValBad")

        # Quick live Anti-Ban check
        if st["game_root_valid"]:
            proxy = guard.scan_proxy_dlls(self.game_root)
            mod_base, rogue = guard.check_pak_cleanliness(self.game_root)
            running = guard.get_running_processes()
            risky = [p for p in running if p.lower() in guard.BLACKLISTED_PROCESS_NAMES]
            if not proxy and not mod_base and not rogue and not risky:
                self._set_tile(self.tile_ace[1], "AN TOÀN", "tileValOk")
            else:
                self._set_tile(self.tile_ace[1], "CẢNH BÁO!", "tileValBad")
        else:
            self._set_tile(self.tile_ace[1], "Chưa kiểm tra", "tileValNeutral")

        dx = read_dx_mode(self.game_root)
        self.rb_dx11.setChecked(dx == "DX11")
        self.rb_dx12.setChecked(dx != "DX11")
        self._poll_game_state()

    def on_browse_game_root(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Chọn thư mục Silver Palace (chứa SilverPalaceClient.exe)",
            str(self.game_root),
        )
        if not chosen:
            return
        cand = Path(chosen)
        if not bvi.is_valid_game_root(cand):
            QMessageBox.warning(
                self,
                "Thư mục không hợp lệ",
                "Không tìm thấy SilverPalaceClient.exe hoặc thư mục SilverPalace/ "
                "trong đường dẫn vừa chọn.",
            )
            return
        self.game_root = cand
        self._save_config()
        self.refresh_status()
        self.append_log(f"[PATH] Đã chọn thư mục game: {cand}")

    def _guard_game_closed(self) -> bool:
        active = is_game_running()
        if active:
            QMessageBox.warning(
                self,
                "Game đang chạy",
                f"Vui lòng đóng game trước khi thay đổi file mod:\n{', '.join(active)}",
            )
            return False
        return True

    def on_install(self) -> None:
        if not self._guard_game_closed():
            return
        self._run_async(
            "Cài đặt bản Việt hóa", lambda: bvi.cmd_install(self.game_root)
        )

    def on_uninstall(self) -> None:
        if not self._guard_game_closed():
            return
        self._run_async(
            "Gỡ bỏ bản Việt hóa", lambda: bvi.cmd_uninstall(self.game_root)
        )

    def on_audit(self) -> None:
        self._run_async(
            "Kiểm tra Anti-Ban Pre-Login",
            lambda: guard.cmd_audit(self.game_root, as_json=False),
        )

    def on_sanitize(self) -> None:
        if not self._guard_game_closed():
            return
        self._run_async(
            "Dọn hàng đợi log Telemetry",
            lambda: guard.cmd_sanitize(self.game_root, dry_run=False),
        )

    def on_verify_pak(self) -> None:
        self._run_async(
            "Kiểm tra toàn vẹn UE5 Pak v11 & SHA-256",
            lambda: bvi.cmd_verify(self.game_root),
        )

    def on_apply_dx(self) -> None:
        mode = "DX11" if self.rb_dx11.isChecked() else "DX12"
        msg = write_dx_mode(self.game_root, mode)
        self.append_log(f"[GFX] {msg}")
        self.refresh_status()

    def on_launch_game(self) -> None:
        if not bvi.is_valid_game_root(self.game_root):
            QMessageBox.warning(
                self, "Lỗi", "Vui lòng chọn đúng thư mục cài đặt Silver Palace."
            )
            return

        # Pre-flight Anti-Ban check
        running = guard.get_running_processes()
        risky = sorted(
            {p for p in running if p.lower() in guard.BLACKLISTED_PROCESS_NAMES}
        )
        if risky:
            ans = QMessageBox.warning(
                self,
                "Cảnh báo Anti-Ban!",
                "Phát hiện công cụ debug/RE đang mở (có thể bị ACE khóa tài khoản):\n"
                f"  {', '.join(risky)}\n\nBạn nên đóng chúng trước! Vẫn muốn mở game?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return

        use_official = self.launch_combo.currentIndex() == 1 and self.official_launcher
        if use_official and self.official_launcher:
            exe = self.official_launcher
            cmd = [str(exe), "--from-startmenu"]
        else:
            exe = self.game_root / "SilverPalaceClient.exe"
            cmd = [str(exe)]

        if not exe.exists():
            QMessageBox.warning(self, "Không tìm thấy EXE", f"Thiếu file: {exe}")
            return

        subprocess.Popen(cmd, cwd=str(exe.parent))  # noqa: S603
        self.append_log(f"[LAUNCH] Đã khởi chạy: {exe}")
        self._poll_game_state()

    def _open_path(self, target: Path) -> None:
        if not target.exists():
            QMessageBox.information(
                self, "Thông báo", f"Đường dẫn chưa tồn tại:\n{target}"
            )
            return
        os.startfile(str(target))  # noqa: S606


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Silver Palace Viet Hoa Mini Launcher"
    )
    parser.add_argument(
        "--smoke-test",
        type=Path,
        default=None,
        help="Render window offscreen/briefly, save PNG screenshot, and exit",
    )
    args = parser.parse_args()

    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLESHEET)

    win = MiniLauncherWindow()
    win.show()

    if args.smoke_test is not None:
        def capture_and_quit() -> None:
            args.smoke_test.parent.mkdir(parents=True, exist_ok=True)
            pix = win.grab()
            pix.save(str(args.smoke_test))
            print(
                f"SMOKE_OK screenshot={args.smoke_test} "
                f"size={pix.width()}x{pix.height()}"
            )
            app.quit()

        QTimer.singleShot(350, capture_and_quit)

    raise SystemExit(app.exec())


if __name__ == "__main__":
    main()
