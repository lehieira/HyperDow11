"""Granular Option Selector for HyperDow11 (Zero-UI Terminal multi-select & CLI resolution)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set


DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent / "catalog.json"


def load_catalog(catalog_path: Optional[Path] = None) -> Dict[str, Any]:
    path = Path(catalog_path) if catalog_path else DEFAULT_CATALOG_PATH
    if not path.exists():
        raise FileNotFoundError(f"Catalog file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def parse_index_tokens(expr: str, max_index: int) -> List[int]:
    """Parses user terminal input like '1,3,5-8' into sorted unique 1-based indices."""
    if not expr or not expr.strip():
        raise ValueError("Empty selection input.")

    indices: Set[int] = set()
    for raw_token in expr.replace(" ", ",").split(","):
        token = raw_token.strip()
        if not token:
            continue
        if "-" in token:
            parts = token.split("-", 1)
            if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
                raise ValueError(f"Invalid range token: '{token}'")
            start, end = int(parts[0]), int(parts[1])
            if start > end or start < 1 or end > max_index:
                raise ValueError(f"Range '{token}' is out of bounds (1..{max_index}).")
            for idx in range(start, end + 1):
                indices.add(idx)
        else:
            if not token.isdigit():
                raise ValueError(f"Invalid index token: '{token}'")
            idx = int(token)
            if idx < 1 or idx > max_index:
                raise ValueError(f"Index '{idx}' is out of bounds (1..{max_index}).")
            indices.add(idx)

    if not indices:
        raise ValueError("No valid option indices provided.")
    return sorted(indices)


class OptionSelector:
    """Stateful granular option selector used by the interactive Terminal checklist."""

    def __init__(self, catalog: Dict[str, Any], initial_preset: Optional[str] = "standard") -> None:
        self.catalog = catalog
        self.all_options: List[Dict[str, Any]] = list(catalog["options"])
        self.selectable_options: List[Dict[str, Any]] = [
            opt for opt in self.all_options if opt.get("selectable", True)
        ]
        self.option_by_id: Dict[str, Dict[str, Any]] = {opt["id"]: opt for opt in self.all_options}
        self._selected: Set[str] = set()
        if initial_preset and initial_preset in catalog.get("presets", {}):
            self.apply_preset(initial_preset)

    def clear(self) -> None:
        self._selected.clear()

    def select_all(self) -> None:
        self._selected = {opt["id"] for opt in self.selectable_options}

    def apply_preset(self, preset_name: str) -> None:
        key = preset_name.strip().lower()
        presets = self.catalog.get("presets", {})
        if key not in presets:
            valid = ", ".join(sorted(presets.keys()))
            raise ValueError(f"Unknown preset '{preset_name}'. Valid presets: {valid}")
        self._selected = {oid for oid in presets[key]["options"] if oid in self.option_by_id}

    def toggle_by_indices(self, expr: str) -> List[str]:
        indices = parse_index_tokens(expr, max_index=len(self.selectable_options))
        toggled: List[str] = []
        for idx in indices:
            oid = self.selectable_options[idx - 1]["id"]
            if oid in self._selected:
                self._selected.remove(oid)
            else:
                self._selected.add(oid)
            toggled.append(oid)
        return toggled

    def toggle_group(self, group_id: str) -> bool:
        """Toggles all selectable options in a group; returns True if enabled, False if disabled."""
        gid = group_id.strip().lower()
        group_opts = [opt["id"] for opt in self.selectable_options if opt["group"] == gid]
        if not group_opts:
            valid = ", ".join(g["id"] for g in self.catalog["groups"] if g["id"] != "debloat")
            raise ValueError(f"Unknown or non-selectable group '{group_id}'. Valid groups: {valid}")
        all_currently_selected = all(oid in self._selected for oid in group_opts)
        if all_currently_selected:
            for oid in group_opts:
                self._selected.discard(oid)
            return False
        for oid in group_opts:
            self._selected.add(oid)
        return True

    def selected_ids(self) -> List[str]:
        """Returns selected option IDs in deterministic catalog execution order."""
        return [opt["id"] for opt in self.selectable_options if opt["id"] in self._selected]

    def selected_options(self) -> List[Dict[str, Any]]:
        return [opt for opt in self.selectable_options if opt["id"] in self._selected]

    def render_menu_lines(self) -> List[str]:
        """Formats the clean numbered Zero-UI Terminal checklist grouped by category."""
        index_by_id = {opt["id"]: idx for idx, opt in enumerate(self.selectable_options, start=1)}
        lines: List[str] = []

        for grp in self.catalog["groups"]:
            gid = grp["id"]
            grp_items = [opt for opt in self.all_options if opt["group"] == gid]
            if not grp_items:
                continue
            lines.append(f"  -- {grp['title']} [group:{gid}] --")
            for opt in grp_items:
                if not opt.get("selectable", True):
                    lines.append(f"     [--] {opt['id']:<18} {opt['label']}")
                    continue
                idx = index_by_id[opt["id"]]
                mark = "x" if opt["id"] in self._selected else " "
                lines.append(f"  [{idx:2d}] [{mark}] {opt['id']:<18} {opt['label']}")
        return lines


def _expand_tokens(catalog: Dict[str, Any], expr: Optional[str]) -> List[str]:
    if not expr or not expr.strip():
        return []

    valid_ids = {opt["id"]: opt for opt in catalog["options"]}
    group_map: Dict[str, List[str]] = {}
    for opt in catalog["options"]:
        if opt.get("selectable", True):
            group_map.setdefault(opt["group"], []).append(opt["id"])

    resolved: List[str] = []
    for raw in expr.split(","):
        token = raw.strip().lower()
        if not token:
            continue
        if token.startswith("group:"):
            gname = token.split(":", 1)[1].strip()
            if gname not in group_map:
                raise ValueError(f"Unknown option or group: '{raw.strip()}'")
            resolved.extend(group_map[gname])
        elif token in group_map:
            resolved.extend(group_map[token])
        elif token in valid_ids:
            if not valid_ids[token].get("selectable", True):
                raise ValueError(f"Option '{token}' is not yet selectable (Coming Soon).")
            resolved.append(token)
        else:
            raise ValueError(f"Unknown option or group: '{raw.strip()}'")

    return resolved


def resolve_cli_selection(
    catalog: Dict[str, Any],
    profile: Optional[str] = None,
    select_expr: Optional[str] = None,
    skip_expr: Optional[str] = None,
) -> List[str]:
    """Resolves final ordered option IDs from CLI --profile, --select, and --skip flags."""
    chosen: Set[str] = set()

    if profile:
        key = profile.strip().lower()
        presets = catalog.get("presets", {})
        if key not in presets:
            valid = ", ".join(sorted(presets.keys()))
            raise ValueError(f"Unknown profile '{profile}'. Valid profiles: {valid}")
        chosen.update(presets[key]["options"])

    if select_expr:
        chosen.update(_expand_tokens(catalog, select_expr))

    if skip_expr:
        to_skip = set(_expand_tokens(catalog, skip_expr))
        chosen.difference_update(to_skip)

    ordered = [
        opt["id"]
        for opt in catalog["options"]
        if opt.get("selectable", True) and opt["id"] in chosen
    ]
    return ordered
