"""Action Panel (tray) command invocation coordinator."""

import logging
import time
from dataclasses import dataclass
from typing import Literal

from src.commands.controller import CommandController
from src.gui.widgets.active_window_border import ActiveWindowBorder
from src.services.tiling import TilingService
from src.windows.manager import WindowManager
from src.windows.operations import cycle_next, cycle_prev

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class InvocationResult:
    """Result returned to UI after command invocation."""

    status: Literal["success", "failure", "cancelled"]
    message: str


class ActionPanelCommandInvoker:
    """Validate, dedupe, execute, and log tray Action Panel commands."""

    def __init__(
        self,
        command_controller: CommandController,
        tiling_service: TilingService,
        window_manager: WindowManager,
        active_border: ActiveWindowBorder,
    ) -> None:
        self._command_controller = command_controller
        self._tiling_service = tiling_service
        self._window_manager = window_manager
        self._active_border = active_border
        self._recent_invocations: dict[tuple[str, str], float] = {}

    def invoke(
        self,
        command_id: str,
        confirmation_state: Literal["not_required", "confirmed", "dismissed"],
        actor_id: str | None = None,
    ) -> InvocationResult:
        """Execute a tray command and return a user-facing outcome."""
        trigger_ts = time.time()
        active = self._window_manager.get_active_window()
        context_id = str(active.hwnd) if active is not None else "none"

        command = self._command_controller.get_action_panel_command(command_id)
        if command is None:
            reason = "Unknown command ID."
            next_step = "Use a command listed in the tray command menu."
            return self._failure(
                command_id, trigger_ts, actor_id, context_id, reason, next_step
            )

        if command.requires_confirmation and confirmation_state == "dismissed":
            message = f"Cancelled: {command.label}."
            self._log_outcome(
                command_id=command_id,
                trigger_ts=trigger_ts,
                actor_id=actor_id,
                context_id=context_id,
                outcome="cancelled",
                error_details="Confirmation dismissed by user.",
            )
            return InvocationResult(status="cancelled", message=message)

        if command.requires_confirmation and confirmation_state == "not_required":
            reason = "Confirmation is required for this command."
            next_step = "Confirm the command in the prompt and try again."
            return self._failure(
                command_id, trigger_ts, actor_id, context_id, reason, next_step
            )

        dedupe_key = (command_id, context_id)
        last_ts = self._recent_invocations.get(dedupe_key)
        if last_ts is not None and (trigger_ts - last_ts) <= 1.0:
            message = f"Cancelled duplicate: {command.label}."
            self._log_outcome(
                command_id=command_id,
                trigger_ts=trigger_ts,
                actor_id=actor_id,
                context_id=context_id,
                outcome="cancelled",
                error_details="Duplicate invocation inside 1000ms window.",
            )
            return InvocationResult(status="cancelled", message=message)

        self._recent_invocations[dedupe_key] = trigger_ts

        try:
            if command_id == "tile_windows":
                self._tiling_service.tile_windows_for_active_platforms()
                message = "Succeeded: Tiled windows."
            elif command_id == "cycle_next":
                hwnd = self._invoke_cycle_next()
                if hwnd is None:
                    reason = "No next window available to activate."
                    next_step = "Open or focus a tracked poker window and retry."
                    return self._failure(
                        command_id,
                        trigger_ts,
                        actor_id,
                        context_id,
                        reason,
                        next_step,
                    )
                message = "Succeeded: Activated next window."
            elif command_id == "cycle_prev":
                hwnd = self._invoke_cycle_prev()
                if hwnd is None:
                    reason = "No previous window available to activate."
                    next_step = "Open or focus a tracked poker window and retry."
                    return self._failure(
                        command_id,
                        trigger_ts,
                        actor_id,
                        context_id,
                        reason,
                        next_step,
                    )
                message = "Succeeded: Activated previous window."
            else:
                reason = "Command is not executable in this release."
                next_step = "Use one of the MVP commands listed in the tray."
                return self._failure(
                    command_id, trigger_ts, actor_id, context_id, reason, next_step
                )
        except Exception as exc:
            reason = f"Execution failed: {type(exc).__name__}: {exc}"
            next_step = "Check logs, fix the failing condition, then retry."
            return self._failure(
                command_id, trigger_ts, actor_id, context_id, reason, next_step
            )

        self._log_outcome(
            command_id=command_id,
            trigger_ts=trigger_ts,
            actor_id=actor_id,
            context_id=context_id,
            outcome="success",
            error_details=None,
        )
        return InvocationResult(status="success", message=message)

    def _invoke_cycle_next(self) -> int | None:
        windows = self._tiling_service.list_active_platform_windows()
        self._window_manager.update_windows(windows)
        hwnd = cycle_next(self._window_manager)
        if hwnd is not None:
            self._active_border.set_target(hwnd)
            self._tiling_service.retile_after_focus_change()
        return hwnd

    def _invoke_cycle_prev(self) -> int | None:
        windows = self._tiling_service.list_active_platform_windows()
        self._window_manager.update_windows(windows)
        hwnd = cycle_prev(self._window_manager)
        if hwnd is not None:
            self._active_border.set_target(hwnd)
            self._tiling_service.retile_after_focus_change()
        return hwnd

    def _failure(
        self,
        command_id: str,
        trigger_ts: float,
        actor_id: str | None,
        context_id: str,
        reason: str,
        next_step: str,
    ) -> InvocationResult:
        message = f"Failed: {reason} Next: {next_step}"
        self._log_outcome(
            command_id=command_id,
            trigger_ts=trigger_ts,
            actor_id=actor_id,
            context_id=context_id,
            outcome="failure",
            error_details=reason,
        )
        return InvocationResult(status="failure", message=message)

    def _log_outcome(
        self,
        command_id: str,
        trigger_ts: float,
        actor_id: str | None,
        context_id: str,
        outcome: str,
        error_details: str | None,
    ) -> None:
        logger.info(
            "action_panel_invocation command_id=%s trigger_ts=%.6f actor_id=%s context_id=%s outcome=%s error_details=%s",
            command_id,
            trigger_ts,
            actor_id,
            context_id,
            outcome,
            error_details,
        )
