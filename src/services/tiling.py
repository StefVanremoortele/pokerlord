"""This module provides a high-level service for handling window tiling
operations."""

import logging

from src.config.store import ConfigStore
from src.windows.manager import (
    list_monitors,
    list_windows,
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

    def tile_windows_for_active_platforms(self) -> None:
        """Tile windows for all active platforms."""
        tiling_config = self._config_store.get("tiling", {})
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

        self._tile_windows_pipeline(target_monitors)

    def list_active_platform_windows(self) -> list:
        """Enumerate all visible windows for every active platform.

        Returns an empty list if no active platforms are configured or none
        have a window_title_substring set.
        """
        active_platform_ids = self._config_store.get("active_platforms", [])
        platforms = self._config_store.get("platforms", {})
        all_windows = []

        for platform_id in active_platform_ids:
            platform_config = platforms.get(platform_id)
            if not platform_config:
                logger.warning("No config found for platform '%s'.", platform_id)
                continue
            substring = platform_config.get("window_title_substring")
            if not substring:
                logger.warning(
                    "Platform '%s' has no 'window_title_substring' set.", platform_id
                )
                continue
            platform_windows = list_windows(title_substring=substring)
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

    def _tile_windows_pipeline(self, monitors: list[MonitorInfo]) -> None:
        """The main pipeline for tiling windows."""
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
                    tile_windows([monitor], monitor_hwnds)
            else:
                monitor = monitors[0]
                target_description = f"monitor {monitor.index} ({monitor.device_name})"
                logger.info(f"Tiling {len(hwnds)} windows on {target_description}.")
                tile_windows(monitors, hwnds)

        except Exception as exc:
            logger.error("Tiling pipeline failed: %s", exc)
