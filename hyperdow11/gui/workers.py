"""Background QThread workers for HyperDow11 Fluent GUI so UI stays smooth at 60fps."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from PySide6.QtCore import QThread, Signal

from hyperdow11.cli import execute_selected_options, run_rollback_workflow
from hyperdow11.core import get_logger
from hyperdow11.modules.preflight import get_system_environment
from hyperdow11.modules.store import get_store_status
from hyperdow11.modules.winget import get_winget_status
from hyperdow11.tui import probe_installed_states
from hyperdow11.verify import run_verification


class ProbeWorker(QThread):
    """Asynchronously probes OS, WinGet, MS Store and installed package states."""

    finished_probe = Signal(dict)
    failed = Signal(str)

    def __init__(self, catalog: Dict[str, Any], parent: Any = None) -> None:
        super().__init__(parent)
        self.catalog = catalog

    def run(self) -> None:
        try:
            env_info = get_system_environment()
            wg_status = get_winget_status()
            st_status = get_store_status()
            item_states = probe_installed_states(self.catalog, wg_status, st_status)
            self.finished_probe.emit(
                {
                    "env_info": env_info,
                    "wg_status": wg_status,
                    "st_status": st_status,
                    "item_states": item_states,
                }
            )
        except Exception as exc:
            self.failed.emit(f"Không thể quét trạng thái hệ thống: {exc}")


class ExecuteWorker(QThread):
    """Runs selected HyperDow11 options in background while streaming live logs to Qt UI."""

    log_emitted = Signal(str, str)
    finished_exec = Signal(int, bool)
    failed = Signal(str)

    def __init__(
        self,
        catalog: Dict[str, Any],
        selected_ids: Sequence[str],
        source_root: Path,
        backup_root: Path,
        work_root: Path,
        workspace: Optional[Path] = None,
        dry_run: bool = False,
        force: bool = False,
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self.catalog = catalog
        self.selected_ids = list(selected_ids)
        self.source_root = Path(source_root)
        self.backup_root = Path(backup_root)
        self.work_root = Path(work_root)
        self.workspace = Path(workspace) if workspace else None
        self.dry_run = dry_run
        self.force = force

    def run(self) -> None:
        logger = get_logger()

        def _sink(level: str, message: str) -> None:
            self.log_emitted.emit(level, message)

        logger.add_listener(_sink)
        try:
            env_info = get_system_environment()
            rc = execute_selected_options(
                catalog=self.catalog,
                env_info=env_info,
                selected_ids=self.selected_ids,
                source_root=self.source_root,
                backup_root=self.backup_root,
                work_root=self.work_root,
                workspace=self.workspace,
                dry_run=self.dry_run,
                force=self.force,
            )
            self.finished_exec.emit(rc, self.dry_run)
        except Exception as exc:
            self.failed.emit(f"Lỗi khi thực thi tác vụ: {exc}")
        finally:
            logger.remove_listener(_sink)


class VerifyWorker(QThread):
    """Runs full system health verification asynchronously."""

    finished_verify = Signal(dict)
    failed = Signal(str)

    def __init__(self, catalog: Dict[str, Any], parent: Any = None) -> None:
        super().__init__(parent)
        self.catalog = catalog

    def run(self) -> None:
        try:
            env_info = get_system_environment()
            result = run_verification(catalog=self.catalog, env_info=env_info)
            self.finished_verify.emit(result)
        except Exception as exc:
            self.failed.emit(f"Lỗi khi kiểm định hệ thống: {exc}")


class RollbackWorker(QThread):
    """Runs rollback from latest backup-state.json asynchronously with live logs."""

    log_emitted = Signal(str, str)
    finished_rollback = Signal(int)
    failed = Signal(str)

    def __init__(
        self,
        catalog: Dict[str, Any],
        backup_root: Path,
        force: bool = False,
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self.catalog = catalog
        self.backup_root = Path(backup_root)
        self.force = force

    def run(self) -> None:
        logger = get_logger()

        def _sink(level: str, message: str) -> None:
            self.log_emitted.emit(level, message)

        logger.add_listener(_sink)
        try:
            env_info = get_system_environment()
            rc = run_rollback_workflow(
                catalog=self.catalog,
                env_info=env_info,
                backup_root=self.backup_root,
                dry_run=False,
                force=self.force,
            )
            self.finished_rollback.emit(rc)
        except Exception as exc:
            self.failed.emit(f"Lỗi khi hoàn tác bản sao lưu: {exc}")
        finally:
            logger.remove_listener(_sink)
