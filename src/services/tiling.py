"""This module provides a high-level service for handling window tiling
operations."""

import logging
import time

import win32gui

from src.config.store import ConfigStore
from src.windows.manager import (
    list_monitors,
    list_windows,
    list_windows_by_parent_process,
    MonitorInfo,
    Window,
    WindowManager,
)
from src.windows.operations import tile_windows


logger = logging.getLogger(__name__)


class TilingService:
    """A service for tiling windows."""

    def __init__(self, config_store: ConfigStore, window_manager: WindowManager):
        self._config_store = config_store
        self._window_manager = window_manager
        self._last_master_hwnd: int | None = None
        self._master_missing_until_explicit_retile = False

    @staticmethod
    def _normalize_tiling_config(raw: object) -> dict[str, object]:
        defaults: dict[str, object] = {
            "mode": "grid",
            "master_ratio": 0.60,
            "master_side": "left",
            "tile_gap_px": 4,
            "preserve_aspect_ratio_grid": False,
            "active_monitor_indices": None,
            "hotkey_monitor_index": 0,
        }
        allowed_modes = {"grid", "vertical", "horizontal", "master-stack"}
        allowed_sides = {"left", "right"}

        if not isinstance(raw, dict):
            return dict(defaults)

        normalized = dict(defaults)

        mode = raw.get("mode", defaults["mode"])
        if isinstance(mode, str) and mode in allowed_modes:
            normalized["mode"] = mode
        else:
            logger.warning("tiling.mode invalid=%r; using default=%r", mode, "grid")

        raw_ratio = raw.get("master_ratio", defaults["master_ratio"])
        try:
            ratio = float(raw_ratio)
        except (TypeError, ValueError):
            logger.warning(
                "tiling.master_ratio invalid=%r; using default=%s",
                raw_ratio,
                defaults["master_ratio"],
            )
            ratio = float(defaults["master_ratio"])
        normalized["master_ratio"] = max(0.50, min(0.80, ratio))

        side = raw.get("master_side", defaults["master_side"])
        if isinstance(side, str) and side in allowed_sides:
            normalized["master_side"] = side
        else:
            logger.warning(
                "tiling.master_side invalid=%r; using default=%r",
                side,
                defaults["master_side"],
            )

        raw_gap = raw.get("tile_gap_px", defaults["tile_gap_px"])
        try:
            gap_px = int(raw_gap)
        except (TypeError, ValueError):
            logger.warning(
                "tiling.tile_gap_px invalid=%r; using default=%s",
                raw_gap,
                defaults["tile_gap_px"],
            )
            gap_px = int(defaults["tile_gap_px"])
        normalized["tile_gap_px"] = max(0, min(24, gap_px))

        raw_preserve_grid = raw.get(
            "preserve_aspect_ratio_grid",
            defaults["preserve_aspect_ratio_grid"],
        )
        if isinstance(raw_preserve_grid, bool):
            normalized["preserve_aspect_ratio_grid"] = raw_preserve_grid
        else:
            logger.warning(
                "tiling.preserve_aspect_ratio_grid invalid=%r; using default=%r",
                raw_preserve_grid,
                defaults["preserve_aspect_ratio_grid"],
            )

        active_indices = raw.get("active_monitor_indices")
        if isinstance(active_indices, list):
            normalized["active_monitor_indices"] = active_indices

        monitor_index = raw.get(
            "hotkey_monitor_index", defaults["hotkey_monitor_index"]
        )
        if isinstance(monitor_index, int):
            normalized["hotkey_monitor_index"] = monitor_index

        return normalized

    def tile_windows_for_active_platforms(self, explicit_retile: bool = True) -> None:
        """Tile windows for all active platforms."""
        tiling_config = self._normalize_tiling_config(
            self._config_store.get("tiling", {})
        )
        active_indices = tiling_config.get("active_monitor_indices")
        all_monitors = list_monitors()

        target_monitors = []
        if active_indices and isinstance(active_indices, list):
            if len(active_indices) > 1:
                # Multi-monitor tiling
                target_monitors = [m for m in all_monitors if m.index in active_indices]
            elif len(active_indices) == 1:
                # Single monitor tiling from active_monitor_indices
                monitor_index = active_indices[0]
                target_monitor = next(
                    (m for m in all_monitors if m.index == monitor_index), None
                )
                if target_monitor:
                    target_monitors.append(target_monitor)
        else:
            # Fallback to hotkey_monitor_index
            monitor_index = tiling_config.get("hotkey_monitor_index", 0)
            target_monitor = next(
                (m for m in all_monitors if m.index == monitor_index), None
            )
            if target_monitor:
                target_monitors.append(target_monitor)

        if not target_monitors:
            logger.warning("No active monitors found for tiling.")
            return

        self._tile_windows_pipeline(
            target_monitors,
            mode=str(tiling_config["mode"]),
            master_ratio=float(tiling_config["master_ratio"]),
            master_side=str(tiling_config["master_side"]),
            tile_gap_px=int(tiling_config["tile_gap_px"]),
            preserve_aspect_ratio_grid=bool(
                tiling_config["preserve_aspect_ratio_grid"]
            ),
            explicit_retile=explicit_retile,
        )

    def retile_after_focus_change(self) -> None:
        """Re-apply layout after explicit focus actions when applicable."""
        tiling_config = self._normalize_tiling_config(
            self._config_store.get("tiling", {})
        )
        if str(tiling_config.get("mode")) != "master-stack":
            return
        self.tile_windows_for_active_platforms(explicit_retile=False)

    def list_active_platform_windows(self) -> list:
        """Enumerate all visible windows for every active platform.

        For each active platform the lookup strategy is chosen in this order:
        1. ``main_process_title_substring`` — finds the launcher/lobby window by
           title, then returns all visible windows owned by its *child processes*
           (the launcher itself is excluded because it lives in the parent PID).
        2. ``window_title_substring`` — legacy title-substring filter applied
           directly to every top-level window (fallback when the child-process
           approach is not configured).

        Returns an empty list if no active platforms are configured or none
        have either field set.
        """
        active_platform_ids = self._config_store.get("active_platforms", [])
        platforms = self._config_store.get("platforms", {})
        all_windows = []

        for platform_id in active_platform_ids:
            platform_config = platforms.get(platform_id)
            if not platform_config:
                logger.warning("No config found for platform '%s'.", platform_id)
                continue

            main_title = platform_config.get("main_process_title_substring")
            substring = platform_config.get("window_title_substring")
            platform_windows: list = []

            if main_title:
                logger.debug(
                    "Platform '%s': using process-tree discovery (main_process_title_substring=%r).",
                    platform_id,
                    main_title,
                )
                platform_windows = list_windows_by_parent_process(main_title)
                if not platform_windows and substring:
                    logger.debug(
                        "Platform '%s': process-tree returned 0 windows; "
                        "falling back to window_title_substring=%r.",
                        platform_id,
                        substring,
                    )
                    platform_windows = list_windows(title_substring=substring)
            elif substring:
                platform_windows = list_windows(title_substring=substring)
            else:
                logger.warning(
                    "Platform '%s' has neither 'main_process_title_substring' "
                    "nor 'window_title_substring' set.",
                    platform_id,
                )
                continue

            all_windows.extend(
                [
                    Window(
                        hwnd=w.hwnd,
                        title=w.title,
                        platform=platform_id,
                        is_active=w.is_active,
                        last_focused=w.last_focused,
                    )
                    for w in platform_windows
                ]
            )

        return all_windows

    def _tile_windows_pipeline(
        self,
        monitors: list[MonitorInfo],
        *,
        mode: str,
        master_ratio: float,
        master_side: str,
        tile_gap_px: int,
        preserve_aspect_ratio_grid: bool,
        explicit_retile: bool,
    ) -> None:
        """The main pipeline for tiling windows."""
        started_at = time.perf_counter()
        try:
            active_platform_ids = self._config_store.get("active_platforms", [])
            if not active_platform_ids:
                logger.warning("No 'active_platforms' set in config.")
                return

            all_windows_to_tile = self.list_active_platform_windows()

            if not all_windows_to_tile:
                logger.info("No visible windows found for any active platform.")
                return

            # M3-T1 — refresh WindowManager state before tiling
            self._window_manager.update_windows(all_windows_to_tile)
            logger.debug(
                "WindowManager updated with %d windows before tiling.",
                len(all_windows_to_tile),
            )

            hwnds = sorted(list(set(w.hwnd for w in all_windows_to_tile)))
            active_window = self._window_manager.get_active_window()
            focused_hwnd = active_window.hwnd if active_window is not None else None
            tiled_cycle_order: list[int] = []

            selected_master_hwnd: int | None = None
            if mode == "master-stack":
                if not explicit_retile and self._master_missing_until_explicit_retile:
                    logger.info(
                        "master_stack_retile_skipped reason=master_missing_waiting_for_explicit_retile"
                    )
                    return

                if (
                    self._last_master_hwnd is not None
                    and self._last_master_hwnd not in hwnds
                ):
                    self._master_missing_until_explicit_retile = True
                    logger.info(
                        "master_stack_master_missing hwnd=%s",
                        self._last_master_hwnd,
                    )
                    if not explicit_retile:
                        return

                if explicit_retile:
                    self._master_missing_until_explicit_retile = False

                if focused_hwnd in hwnds:
                    selected_master_hwnd = focused_hwnd
                elif self._last_master_hwnd in hwnds:
                    selected_master_hwnd = self._last_master_hwnd
                elif explicit_retile and hwnds:
                    selected_master_hwnd = hwnds[0]
                else:
                    logger.info(
                        "master_stack_retile_skipped reason=no_focused_eligible_window"
                    )
                    return

            if len(monitors) > 1:
                # Distribute windows across monitors
                num_monitors = len(monitors)
                num_windows = len(hwnds)

                win_idx = 0
                for i, monitor in enumerate(sorted(monitors, key=lambda m: m.index)):
                    wins_per_mon = num_windows // num_monitors
                    if i < num_windows % num_monitors:
                        wins_per_mon += 1

                    monitor_hwnds = hwnds[win_idx : win_idx + wins_per_mon]
                    win_idx += wins_per_mon

                    if not monitor_hwnds:
                        continue

                    target_description = (
                        f"monitor {monitor.index} ({monitor.device_name})"
                    )
                    logger.info(
                        f"Tiling {len(monitor_hwnds)} windows on {target_description}."
                    )

                    monitor_master = (
                        selected_master_hwnd
                        if selected_master_hwnd is not None
                        and selected_master_hwnd in monitor_hwnds
                        else None
                    )
                    tiled_cycle_order.extend(monitor_hwnds)
                    tile_windows(
                        [monitor],
                        monitor_hwnds,
                        mode=mode,
                        master_hwnd=monitor_master,
                        master_ratio=master_ratio,
                        master_side=master_side,
                        tile_gap_px=tile_gap_px,
                        preserve_aspect_ratio_grid=preserve_aspect_ratio_grid,
                        toggle=explicit_retile,
                    )
            else:
                monitor = monitors[0]
                target_description = f"monitor {monitor.index} ({monitor.device_name})"
                logger.info(f"Tiling {len(hwnds)} windows on {target_description}.")
                tiled_cycle_order.extend(hwnds)

                tile_windows(
                    monitors,
                    hwnds,
                    mode=mode,
                    master_hwnd=selected_master_hwnd,
                    master_ratio=master_ratio,
                    master_side=master_side,
                    tile_gap_px=tile_gap_px,
                    preserve_aspect_ratio_grid=preserve_aspect_ratio_grid,
                    toggle=explicit_retile,
                )

            if explicit_retile and tiled_cycle_order:
                def _pos_key(hwnd: int) -> tuple[int, int]:
                    try:
                        left, top, _r, _b = win32gui.GetWindowRect(hwnd)
                        return (top, left)
                    except Exception:
                        return (0, 0)

                tiled_cycle_order.sort(key=_pos_key)
                self._window_manager.set_cycle_order(tiled_cycle_order)
                logger.debug(
                    "Updated cycle order with %d windows from tiling run.",
                    len(tiled_cycle_order),
                )

            if mode == "master-stack":
                self._last_master_hwnd = selected_master_hwnd
                logger.info(
                    "master_stack_layout_applied master_hwnd=%s ratio=%.3f side=%s tile_gap_px=%d explicit_retile=%s",
                    selected_master_hwnd,
                    master_ratio,
                    master_side,
                    tile_gap_px,
                    explicit_retile,
                )
            else:
                self._last_master_hwnd = None
                self._master_missing_until_explicit_retile = False

        except Exception as exc:
            logger.error("Tiling pipeline failed: %s", exc)
        finally:
            elapsed_ms = (time.perf_counter() - started_at) * 1000.0
            logger.info(
                "tiling_pipeline_complete mode=%s duration_ms=%.2f", mode, elapsed_ms
            )
