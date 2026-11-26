"""First-run setup window: the three macOS permissions with live status, and launch at login.

Shown on start when a permission is missing, and from the menu ("Setup and permissions…").
PyObjC classes are built lazily so importing this module needs no display.
"""
import os
import plistlib
import subprocess
import sys

from i18n import t

AGENT_LABEL = "local.bo.dictate"
AGENT_PATH = os.path.expanduser(f"~/Library/LaunchAgents/{AGENT_LABEL}.plist")
PANE = "x-apple.systempreferences:com.apple.preference.security?Privacy_"

# (key, title, why, privacy pane)
PERMISSIONS = (
    ("microphone", "Microphone", "To hear you while the hotkey is held.", "Microphone"),
    ("input", "Input Monitoring", "To notice the hotkey in any app.", "ListenEvent"),
    ("access", "Accessibility", "To paste text and replace the selection (Cmd+V / Cmd+C).", "Accessibility"),
)


def status(key):
    """True granted, False denied or not asked yet, None when it cannot be determined."""
    try:
        if key == "microphone":
            import AVFoundation

            return AVFoundation.AVCaptureDevice.authorizationStatusForMediaType_("soun") == 3
        import Quartz

        if key == "input":
            return bool(Quartz.CGPreflightListenEventAccess())
        return bool(Quartz.CGPreflightPostEventAccess())
    except Exception:
        return None


def missing():
    return [key for key, *_ in PERMISSIONS if status(key) is False]


def request(key, pane):
    """Ask macOS for the permission (shows its own prompt once), then open the matching pane."""
    try:
        if key == "microphone":
            import AVFoundation

            if AVFoundation.AVCaptureDevice.authorizationStatusForMediaType_("soun") == 0:
                AVFoundation.AVCaptureDevice.requestAccessForMediaType_completionHandler_("soun", lambda ok: None)
                return
        else:
            import Quartz

            (Quartz.CGRequestListenEventAccess if key == "input" else Quartz.CGRequestPostEventAccess)()
    except Exception:
        pass
    subprocess.run(["/usr/bin/open", PANE + pane], check=False)


def app_bundle():
    executable = os.path.realpath(sys.executable)
    marker = ".app/Contents/MacOS/"
    if marker in executable:
        return executable.split(marker)[0] + ".app"
    return None


def autostart_enabled():
    return os.path.exists(AGENT_PATH)


def set_autostart(enabled):
    """LaunchAgent that opens the .app at login. Does nothing when not running from a bundle."""
    if not enabled:
        try:
            os.remove(AGENT_PATH)
        except FileNotFoundError:
            pass
        return True
    bundle = app_bundle()
    if bundle is None:
        return False
    os.makedirs(os.path.dirname(AGENT_PATH), exist_ok=True)
    with open(AGENT_PATH, "wb") as stream:
        plistlib.dump({"Label": AGENT_LABEL, "ProgramArguments": ["/usr/bin/open", "-a", bundle],
                       "RunAtLoad": True}, stream)
    return True


_state = {}


def _classes():
    if not _state:
        import AppKit
        import objc

        class Target(AppKit.NSObject):
            def invoke_(self, sender):
                sender.representedObject()()

            def tick_(self, timer):
                refresh = _state.get("refresh")
                if refresh is not None:
                    refresh()

        _state["target"] = Target
        _state["objc"] = objc
    return _state["target"]


def show():
    """Open (or raise) the setup window. Must be called on the main thread."""
    import AppKit
    from Foundation import NSTimer

    window = _state.get("window")
    if window is not None:
        window.makeKeyAndOrderFront_(None)
        AppKit.NSApp.activateIgnoringOtherApps_(True)
        return
    target = _classes().alloc().init()
    _state["target_obj"] = target
    width, row = 480, 64
    height = 150 + row * len(PERMISSIONS) + 70
    window = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        AppKit.NSMakeRect(0, 0, width, height),
        AppKit.NSWindowStyleMaskTitled | AppKit.NSWindowStyleMaskClosable, AppKit.NSBackingStoreBuffered, False)
    window.setTitle_(t("Dictate — setup"))
    window.setReleasedWhenClosed_(False)
    window.center()
    content = window.contentView()

    def label(text, x, y, w, h, size=13, bold=False, color=None, wrap=False):
        field = AppKit.NSTextField.labelWithString_(text)
        field.setFrame_(AppKit.NSMakeRect(x, y, w, h))
        font = AppKit.NSFont.boldSystemFontOfSize_(size) if bold else AppKit.NSFont.systemFontOfSize_(size)
        field.setFont_(font)
        if color is not None:
            field.setTextColor_(color)
        if wrap:
            field.setLineBreakMode_(AppKit.NSLineBreakByWordWrapping)
            field.setMaximumNumberOfLines_(3)
        content.addSubview_(field)
        return field

    def button(title, x, y, w, action, h=28):
        control = AppKit.NSButton.alloc().initWithFrame_(AppKit.NSMakeRect(x, y, w, h))
        control.setTitle_(title)
        control.setBezelStyle_(AppKit.NSBezelStyleRounded)
        control.setTarget_(target)
        control.setAction_("invoke:")
        control.setRepresentedObject_(action)
        content.addSubview_(control)
        return control

    label(t("Welcome to Dictate"), 24, height - 48, width - 48, 24, 18, True)
    label(t("Hold the hotkey and speak — the text appears where your cursor is. macOS needs three permissions for this."), 24, height - 100, width - 48, 40, 12,
          color=AppKit.NSColor.secondaryLabelColor(), wrap=True)

    rows = {}
    top = height - 120
    for index, (key, title, why, pane) in enumerate(PERMISSIONS):
        y = top - (index + 1) * row
        label(t(title), 24, y + 30, 230, 18, 13, True)
        label(t(why), 24, y + 8, 290, 18, 11, color=AppKit.NSColor.secondaryLabelColor())
        mark = label("", 322, y + 30, 20, 20, 15)
        action = button(t("Grant…"), 350, y + 16, 106, lambda k=key, p=pane: request(k, p))
        rows[key] = (mark, action)

    autostart = AppKit.NSButton.checkboxWithTitle_target_action_(t("Launch Dictate at login"), None, None)
    autostart.setFrame_(AppKit.NSMakeRect(24, 62, width - 48, 22))
    autostart.setState_(1 if autostart_enabled() else 0)
    autostart.setTarget_(target)
    autostart.setAction_("invoke:")
    autostart.setRepresentedObject_(lambda: set_autostart(bool(autostart.state())) or autostart.setState_(
        1 if autostart_enabled() else 0))
    content.addSubview_(autostart)
    done = button(t("Done"), width - 24 - 110, 16, 110, lambda: window.close())
    done.setKeyEquivalent_("\r")

    def refresh():
        for key, (mark, action) in rows.items():
            ok = status(key)
            mark.setStringValue_("✓" if ok else ("•" if ok is None else "✗"))
            mark.setTextColor_(AppKit.NSColor.systemGreenColor() if ok else AppKit.NSColor.systemOrangeColor())
            action.setHidden_(bool(ok))

    _state["refresh"] = refresh
    refresh()
    _state["timer"] = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
        1.0, target, "tick:", None, True)
    _state["window"] = window
    window.makeKeyAndOrderFront_(None)
    AppKit.NSApp.activateIgnoringOtherApps_(True)
