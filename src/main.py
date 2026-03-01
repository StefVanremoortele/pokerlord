"""Application entry point."""

import ctypes
import logging
import os
import signal
import sys


# Ensure repo root is on the path when running as `python src/main.py`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtWidgets import QApplication

import keyboard

from src.app_state import AppState
from src.actions.keystroke import KeystrokeAction
from src.actions.planner import plan_command
from src.commands.controller import CommandController
from src.commands.action_panel import ActionPanelCommandInvoker
from src.config.key_binds import KeyBindStore
from src.config.store import ConfigStore
from src.gui.tray import TrayController
from src.gui.widgets.active_window_border import ActiveWindowBorder
from src.gui.widgets.voice_command_overlay import VoiceCommandOverlay

# from src.gui.widgets.window_picker import WindowPicker # No longer needed
from src.services.tiling import TilingService
from src.voice.runtime import VoiceRuntime
from src.voice.speech_decoder import FinalRecognition, resolve_model_path
from src.windows.dispatcher import dispatch as dispatch_keystroke
from src.windows.manager import list_windows, list_monitors, MonitorInfo
from src.windows.operations import cycle_next, cycle_prev, tile_windows, activate_window_at_index


logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


class VoiceConfigurationError(RuntimeError):
    """Raised when enabled voice configuration is missing or invalid."""


def _normalize_keyword_map(raw_map: object) -> dict[str, str]:
    if not isinstance(raw_map, dict) or not raw_map:
        raise VoiceConfigurationError(
            "voice.keyword_map must be a non-empty object when voice is enabled."
        )

    normalized: dict[str, str] = {}
    for raw_keyword, raw_command_id in raw_map.items():
        if not isinstance(raw_keyword, str) or not isinstance(raw_command_id, str):
            raise VoiceConfigurationError(
                "voice.keyword_map keys and values must be strings."
            )

        keyword = CommandController.normalize_text(raw_keyword)
        command_id = raw_command_id.strip()
        if not keyword or not command_id:
            raise VoiceConfigurationError(
                "voice.keyword_map entries must have non-empty keyword and command ID."
            )

        if keyword in normalized and normalized[keyword] != command_id:
            raise VoiceConfigurationError(
                f"voice.keyword_map has conflicting mappings for keyword {keyword!r}."
            )
        normalized[keyword] = command_id

    if "fold" not in normalized:
        raise VoiceConfigurationError(
            "voice.keyword_map must include a mapping for keyword 'fold'."
        )

    return normalized


def _normalize_voice_overlay_config(raw_overlay: object) -> dict[str, object]:
    defaults: dict[str, object] = {
        "enabled": False,
        "duration_seconds": 3.0,
        "position": "top-center",
        "text_size": 14,
    }
    allowed_positions = {
        "top-left",
        "top-center",
        "top-right",
        "bottom-left",
        "bottom-center",
        "bottom-right",
    }

    if not isinstance(raw_overlay, dict):
        return defaults

    normalized = dict(defaults)

    raw_enabled = raw_overlay.get("enabled")
    if isinstance(raw_enabled, bool):
        normalized["enabled"] = raw_enabled

    raw_duration = raw_overlay.get("duration_seconds", defaults["duration_seconds"])
    try:
        duration = float(raw_duration)
    except (TypeError, ValueError):
        logger.warning(
            "voice.overlay.duration_seconds invalid=%r; using default=%s",
            raw_duration,
            defaults["duration_seconds"],
        )
        duration = float(defaults["duration_seconds"])
    normalized["duration_seconds"] = max(1.0, min(10.0, duration))

    raw_position = raw_overlay.get("position", defaults["position"])
    if isinstance(raw_position, str) and raw_position in allowed_positions:
        normalized["position"] = raw_position
    else:
        logger.warning(
            "voice.overlay.position invalid=%r; using default=%r",
            raw_position,
            defaults["position"],
        )

    raw_text_size = raw_overlay.get("text_size", defaults["text_size"])
    try:
        text_size = int(raw_text_size)
    except (TypeError, ValueError):
        logger.warning(
            "voice.overlay.text_size invalid=%r; using default=%s",
            raw_text_size,
            defaults["text_size"],
        )
        text_size = int(defaults["text_size"])
    normalized["text_size"] = max(10, min(32, text_size))

    return normalized


def main() -> None:
    # --- DPI Awareness -------------------------------------------------------
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        # Fallback for older Windows or non-Windows systems
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    app = QApplication(sys.argv)

    app.setApplicationName("Tablelord")
    app.setQuitOnLastWindowClosed(False)

    app_state = AppState()

    # --- ConfigStore ---------------------------------------------------------
    config_store = ConfigStore()  # noqa: F841
    try:
        config_store.load()
        app_state.set_idle()
    except Exception as exc:
        app_state.set_error("ConfigStore", exc)

    # --- KeyBindStore --------------------------------------------------------
    key_bind_store = KeyBindStore()  # noqa: F841
    try:
        key_bind_store.load()
    except Exception as exc:
        app_state.set_error("KeyBindStore", exc)

    # --- CommandController ----------------------------------------------------
    command_controller: CommandController | None = None
    try:
        command_controller = CommandController()
    except Exception as exc:
        app_state.set_error("CommandController", exc)

    # --- Active window border overlay ----------------------------------------
    active_border = ActiveWindowBorder(config_store, app_state.window_manager)

    # --- Tiling Service ------------------------------------------------------
    tiling_service = TilingService(config_store, app_state.window_manager)

    action_panel_invoker: ActionPanelCommandInvoker | None = None
    if command_controller is not None:
        action_panel_invoker = ActionPanelCommandInvoker(
            command_controller=command_controller,
            tiling_service=tiling_service,
            window_manager=app_state.window_manager,
            active_border=active_border,
        )

    voice_overlay_cfg = _normalize_voice_overlay_config(
        config_store.get("voice", {}).get("overlay", {})
        if isinstance(config_store.get("voice", {}), dict)
        else {}
    )
    voice_overlay: VoiceCommandOverlay | None = None
    if bool(voice_overlay_cfg.get("enabled", False)):
        voice_overlay = VoiceCommandOverlay(
            duration_seconds=float(voice_overlay_cfg["duration_seconds"]),
            position=str(voice_overlay_cfg["position"]),
            text_size=int(voice_overlay_cfg["text_size"]),
        )
        logger.info(
            "voice_overlay status=enabled duration_seconds=%.2f position=%s text_size=%s",
            float(voice_overlay_cfg["duration_seconds"]),
            str(voice_overlay_cfg["position"]),
            int(voice_overlay_cfg["text_size"]),
        )
    else:
        logger.info("voice_overlay status=disabled")

    def _dispatch_intent(intent, source: str, mapped_command_id: str | None = None):
        windows = tiling_service.list_active_platform_windows()
        app_state.window_manager.update_windows(windows)

        action = plan_command(intent, app_state.window_manager, key_bind_store)
        if action is None:
            logger.warning(
                "Command could not be planned: source=%s intent=%s raw_text=%r mapped_command_id=%s",
                source,
                intent.intent_name,
                intent.raw_text,
                mapped_command_id,
            )
            return None

        result = dispatch_keystroke(action, app_state.window_manager)
        logger.info(
            "command_dispatch source=%s intent=%s mapped_command_id=%s status=%s reason=%s",
            source,
            intent.intent_name,
            mapped_command_id,
            result.status,
            result.reason,
        )
        return result

    # --- Hotkey relay ---------------------------------------------------------
    # The keyboard library fires callbacks on its own background thread.
    # Calling Win32 APIs (SetForegroundWindow, AttachThreadInput) or Qt widget
    # methods from that thread is unsafe.  We use a QObject with pyqtSignals
    # so that Qt automatically delivers the work to the main thread via the
    # event loop (queued connection), keeping the hook thread free.

    class _HotkeyRelay(QObject):
        tile = pyqtSignal()
        cycle_fwd = pyqtSignal()
        cycle_bwd = pyqtSignal()
        test_fold = pyqtSignal()
        voice_final = pyqtSignal(str, float, str)
        voice_error = pyqtSignal(str)
        activate_at = pyqtSignal(int)

    relay = _HotkeyRelay()

    @relay.tile.connect
    def _do_tile() -> None:
        logger.debug("Tiling hotkey pressed.")
        try:
            tiling_service.tile_windows_for_active_platforms()
        except Exception as exc:
            logger.error("Error during tiling: %s", exc)
            app_state.set_error("Tiling Hotkey", exc)

    @relay.cycle_fwd.connect
    def _do_cycle_next() -> None:
        logger.debug("Cycle-next hotkey pressed.")
        try:
            windows = tiling_service.list_active_platform_windows()
            app_state.window_manager.update_windows(windows)
            hwnd = cycle_next(app_state.window_manager)
            if hwnd is not None:
                active_border.set_target(hwnd)
                tiling_service.retile_after_focus_change()
        except Exception as exc:
            logger.error("Error during cycle-next: %s", exc)

    @relay.cycle_bwd.connect
    def _do_cycle_prev() -> None:
        logger.debug("Cycle-prev hotkey pressed.")
        try:
            windows = tiling_service.list_active_platform_windows()
            app_state.window_manager.update_windows(windows)
            hwnd = cycle_prev(app_state.window_manager)
            if hwnd is not None:
                active_border.set_target(hwnd)
                tiling_service.retile_after_focus_change()
        except Exception as exc:
            logger.error("Error during cycle-prev: %s", exc)

    @relay.activate_at.connect
    def _do_activate_at(index: int) -> None:
        logger.debug("Activate-at hotkey pressed index=%d.", index)
        try:
            windows = tiling_service.list_active_platform_windows()
            app_state.window_manager.update_windows(windows)
            hwnd = activate_window_at_index(app_state.window_manager, index)
            if hwnd is not None:
                active_border.set_target(hwnd)
                tiling_service.retile_after_focus_change()
        except Exception as exc:
            logger.error("Error during activate-at index=%d: %s", index, exc)

    @relay.test_fold.connect
    def _do_test_fold() -> None:
        logger.debug("Test fold hotkey pressed.")
        try:
            debug_command("fold")
        except Exception as exc:
            logger.error("Error during test fold command dispatch: %s", exc)

    voice_runtime: VoiceRuntime | None = None
    voice_dispatch_enabled = False
    voice_keyword_map: dict[str, str] = {}
    voice_commands: dict[str, str] = {}
    last_voice_signature: str | None = None
    last_voice_signature_ts = 0.0

    @relay.voice_final.connect
    def _do_voice_final(text: str, recognized_ts: float, signature: str) -> None:
        nonlocal last_voice_signature, last_voice_signature_ts

        logger.info("voice_recognized text=%r", text)
        logger.info("voice_recognition_final_received ts=%.6f", recognized_ts)

        normalized_text = CommandController.normalize_text(text)
        command_id = voice_keyword_map.get(normalized_text)
        direct_keystroke = (
            voice_commands.get(normalized_text) if command_id is None else None
        )
        match_state = (
            "matched"
            if command_id is not None or direct_keystroke is not None
            else "unmatched"
        )

        logger.info(
            "voice_overlay_event should_show=%s state=%s text=%r",
            voice_overlay is not None,
            match_state,
            text,
        )

        if voice_overlay is not None:
            try:
                logger.info("voice_overlay_show requested")
                voice_overlay.show_recognition(
                    phrase_text=text,
                    state=match_state,
                    recognized_ts=recognized_ts,
                )
            except Exception as exc:
                logger.warning("voice_overlay update_failed error=%s", exc)
        else:
            logger.info("voice_overlay_suppressed reason=disabled")

        if not voice_dispatch_enabled:
            logger.info("voice_match result=skipped reason=voice_disabled")
            return

        if command_id is None and direct_keystroke is None:
            logger.info("voice_match result=no-match text=%r", normalized_text)
            return

        logger.info(
            "voice_match result=match text=%r command_id=%s direct_keystroke=%s",
            normalized_text,
            command_id,
            direct_keystroke,
        )

        if (
            signature == last_voice_signature
            and (recognized_ts - last_voice_signature_ts) <= 1.0
        ):
            logger.info(
                "voice_dispatch command_id=%s outcome=cancelled reason=duplicate_finalized_result",
                command_id,
            )
            return

        last_voice_signature = signature
        last_voice_signature_ts = recognized_ts

        # --- Direct voice→keystroke command (bypasses command pipeline) ---
        if direct_keystroke is not None:
            windows = tiling_service.list_active_platform_windows()
            app_state.window_manager.update_windows(windows)
            action = KeystrokeAction(keystrokes=[direct_keystroke])
            result = dispatch_keystroke(action, app_state.window_manager)
            logger.info(
                "voice_direct_dispatch keyword=%r keystroke=%s status=%s reason=%s",
                normalized_text,
                direct_keystroke,
                result.status,
                result.reason,
            )
            return

        # --- Window management voice commands --------------------------------
        if command_id == "cycle_next":
            relay.cycle_fwd.emit()
            logger.info("voice_dispatch command_id=cycle_next outcome=emitted")
            return
        if command_id == "cycle_prev":
            relay.cycle_bwd.emit()
            logger.info("voice_dispatch command_id=cycle_prev outcome=emitted")
            return
        if command_id == "tile_windows":
            relay.tile.emit()
            logger.info("voice_dispatch command_id=tile_windows outcome=emitted")
            return
        for _i in range(1, 10):
            if command_id == f"activate_{_i}":
                relay.activate_at.emit(_i - 1)
                logger.info(
                    "voice_dispatch command_id=%s outcome=emitted index=%d",
                    command_id,
                    _i - 1,
                )
                return

        # --- Action panel command (cycle_next, cycle_prev, tile_windows) ---
        if command_id is not None and action_panel_invoker is not None:
            if command_controller.get_action_panel_command(command_id) is not None:
                ap_result = action_panel_invoker.invoke(
                    command_id=command_id,
                    confirmation_state="not_required",
                    actor_id="voice",
                )
                logger.info(
                    "voice_dispatch command_id=%s outcome=%s reason=%s",
                    command_id,
                    ap_result.status,
                    ap_result.message,
                )
                return

        if command_controller is None:
            logger.error(
                "voice_dispatch command_id=%s outcome=failure reason=no_controller",
                command_id,
            )
            return

        intent = command_controller.intent_from_command_id(
            command_id,
            raw_text=f"voice:{text}",
        )
        if intent is None:
            logger.error(
                "voice_dispatch command_id=%s outcome=failure reason=unknown_command_id",
                command_id,
            )
            return

        dispatch_result = _dispatch_intent(
            intent,
            source="voice",
            mapped_command_id=command_id,
        )
        if dispatch_result is None:
            logger.error(
                "voice_dispatch command_id=%s outcome=failure reason=planning_failed",
                command_id,
            )
            return

        logger.info(
            "voice_dispatch command_id=%s outcome=%s reason=%s",
            command_id,
            dispatch_result.status,
            dispatch_result.reason,
        )

    @relay.voice_error.connect
    def _do_voice_runtime_error(message: str) -> None:
        nonlocal voice_dispatch_enabled
        voice_dispatch_enabled = False
        logger.error("voice_runtime_error message=%s", message)
        app_state.set_error("VoiceSubsystem", RuntimeError(message))

    def _on_voice_final(result: FinalRecognition) -> None:
        relay.voice_final.emit(result.text, result.timestamp, result.signature)

    def _on_voice_runtime_error(exc: Exception) -> None:
        relay.voice_error.emit(str(exc))

    try:
        voice_section = config_store.get("voice", {})
        if not isinstance(voice_section, dict):
            raise VoiceConfigurationError("voice config must be an object.")

        if bool(voice_section.get("enabled", False)):
            if command_controller is None:
                raise VoiceConfigurationError(
                    "Voice recognition requires CommandController initialization."
                )

            voice_keyword_map = _normalize_keyword_map(voice_section.get("keyword_map"))
            model_path = resolve_model_path(
                str(voice_section.get("model_path", "")).strip(),
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            )
            silence_threshold_ms = int(voice_section.get("silence_threshold_ms", 250))
            silence_rms_threshold = int(voice_section.get("silence_rms_threshold", 500))

            # Direct voice→keystroke commands (bypass command pipeline).
            raw_commands = voice_section.get("commands", {})
            if not isinstance(raw_commands, dict):
                raise VoiceConfigurationError("voice.commands must be an object.")
            for word, keystroke in raw_commands.items():
                norm = CommandController.normalize_text(str(word))
                if norm:
                    voice_commands[norm] = str(keystroke)

            # Build vocabulary from both keyword_map and direct commands.
            all_keywords = list(voice_keyword_map.keys()) + list(voice_commands.keys())
            vocabulary = all_keywords if all_keywords else None

            voice_runtime = VoiceRuntime(
                model_path=model_path,
                on_final=_on_voice_final,
                on_runtime_error=_on_voice_runtime_error,
                silence_threshold_ms=silence_threshold_ms,
                silence_rms_threshold=silence_rms_threshold,
                vocabulary=vocabulary,
            )
            voice_runtime.start()
            voice_dispatch_enabled = True
            logger.info(
                "voice_subsystem status=enabled model_path=%s keyword_count=%d",
                model_path,
                len(voice_keyword_map),
            )
        else:
            logger.info("voice_subsystem status=disabled")
    except Exception as exc:
        voice_dispatch_enabled = False
        logger.error("voice_subsystem status=disabled reason=%s", exc)
        app_state.set_error("VoiceSubsystem", exc)

    try:
        global_binds = key_bind_store.get("global", {})

        tile_hotkey = global_binds.get("tile_windows")
        if tile_hotkey:
            keyboard.add_hotkey(tile_hotkey, relay.tile.emit)
            logger.info("Registered tiling hotkey: %s", tile_hotkey)

        cycle_next_key = global_binds.get("cycle_next")
        if cycle_next_key:
            keyboard.add_hotkey(cycle_next_key, relay.cycle_fwd.emit)
            logger.info("Registered cycle-next hotkey: %s", cycle_next_key)

        cycle_prev_key = global_binds.get("cycle_prev")
        if cycle_prev_key:
            keyboard.add_hotkey(cycle_prev_key, relay.cycle_bwd.emit)
            logger.info("Registered cycle-prev hotkey: %s", cycle_prev_key)

        for i in range(1, 10):
            key = global_binds.get(f"activate_{i}")
            if key:
                idx = i - 1  # convert to 0-based
                keyboard.add_hotkey(key, lambda x=idx: relay.activate_at.emit(x))
                logger.info("Registered activate-%d hotkey: %s", i, key)

        keyboard.add_hotkey("ctrl+q", relay.test_fold.emit)
        logger.info("Registered test fold hotkey: ctrl+q")

    except Exception as exc:
        logger.error("Failed to register hotkeys: %s", exc)
        app_state.set_error("Hotkey Registration", exc)

    # --- Debug callback for tray ---------------------------------------------
    def debug_command(text: str) -> None:
        if command_controller is None:
            logger.warning(
                "Debug command ignored — CommandController failed to initialize."
            )
            return

        intent = command_controller.process_text(text)
        if intent is None:
            logger.info("Debug command rejected: %r", text)
            return

        result = _dispatch_intent(intent, source="debug_text")
        if result is None:
            logger.warning(
                "Debug command could not be planned: intent=%s raw_text=%r",
                intent.intent_name,
                text,
            )

    def action_command(command_id: str, confirmation_state: str):
        if action_panel_invoker is None:
            logger.warning(
                "Action command ignored — ActionPanelCommandInvoker not initialized."
            )
            return None
        return action_panel_invoker.invoke(
            command_id=command_id,
            confirmation_state=confirmation_state,
            actor_id="tray_user",
        )

    # --- Tray ----------------------------------------------------------------
    def quit_app() -> None:
        logger.info("Shutting down.")
        if voice_runtime is not None:
            voice_runtime.stop()
        app.quit()

    tray = TrayController(
        app_state,
        config_store,
        tiling_service=tiling_service,
        quit_callback=quit_app,
        debug_command_callback=debug_command,
        action_commands=(
            command_controller.get_action_panel_catalog()
            if command_controller is not None
            else []
        ),
        action_command_callback=action_command,
    )

    # Reflect initial state on tray (listener fires on future changes only)
    tray.update_state(app_state.status)

    # --- OS signal handling --------------------------------------------------
    signal.signal(signal.SIGINT, lambda s, f: quit_app())
    signal.signal(signal.SIGTERM, lambda s, f: quit_app())

    # Periodically yield to Python so it can deliver pending signals.
    # Without this, app.exec() never returns control to the interpreter
    # and Ctrl+C from the terminal is silently ignored.
    signal_timer = QTimer()  # noqa: F841
    signal_timer.start(500)
    signal_timer.timeout.connect(lambda: None)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
