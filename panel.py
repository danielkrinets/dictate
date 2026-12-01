"""Compact dark Dictate window (300×400) that is born out of the capsule on right click.
Tabs: General, Models, History. The birth is a Core Animation drop: a dark blob in the capsule's colour
swells out of the capsule, bulges, stretches into the window shape, and only then the content fades in.
PyObjC classes are built lazily so importing this module needs no display. `dm` is the dictate_mac module,
passed in to avoid a circular import. Page views are flipped: y grows downwards."""
import time

from i18n import t

WIDTH, HEIGHT = 300, 400
RADIUS = 16
GAP = 14                  # between the capsule and the window
PAD = 30                  # transparent margin for the shadow
HEADER = 84               # title row + tabs
FOOTER = 34
GITHUB_URL = "https://github.com/danielkrinets/dictate"
AUTHOR = "Daniel Krinets"
PILL_RGBA = (0.11, 0.11, 0.12, 0.96)
_state = {}
_actions = {}
_counter = [1000]

VENDOR_APPS = {"claude": ("com.anthropic.claudefordesktop",), "chatgpt": ("com.openai.chat", "com.openai.codex"),
               "turbo": ("com.openai.chat", "com.openai.codex"), "small": ("com.openai.chat", "com.openai.codex"),
               "large": ("com.openai.chat", "com.openai.codex")}
VENDOR_NAMES = {"claude": "Anthropic", "chatgpt": "OpenAI", "qwen": "Qwen · on this Mac",
                "turbo": "Whisper · on this Mac", "small": "Whisper · on this Mac", "large": "Whisper · on this Mac"}
# Apps offered for pinning when installed, besides whatever is running now.
PIN_APPS = ("net.whatsapp.WhatsApp", "ru.keepcoder.Telegram", "org.telegram.desktop", "com.hnc.Discord",
            "com.tinyspeck.slackmacgap", "com.apple.MobileSMS", "com.apple.mail", "com.apple.Notes",
            "org.whispersystems.signal-desktop", "com.viber.osx", "us.zoom.xos", "com.microsoft.teams2",
            "com.apple.Safari", "com.google.Chrome", "company.thebrowser.Browser", "org.mozilla.firefox",
            "com.brave.Browser", "com.microsoft.edgemac", "com.operasoftware.Opera", "ru.yandex.desktop.yandex-browser",
            "com.vivaldi.Vivaldi", "com.anthropic.claudefordesktop", "com.openai.chat", "com.openai.codex",
            "notion.id", "md.obsidian", "com.todesktop.230313mzl4w4u92", "com.microsoft.VSCode", "com.apple.dt.Xcode",
            "com.apple.Terminal", "com.googlecode.iterm2", "com.apple.iWork.Pages", "com.microsoft.Word",
            "com.figma.Desktop", "com.linear", "com.apple.TextEdit")
GREEN = (0.2, 0.78, 0.35)
BLUE, PURPLE, ORANGE, RED, GRAY = ((0.04, 0.52, 1.0), (0.69, 0.32, 0.87), (1.0, 0.62, 0.04), (1.0, 0.27, 0.23),
                                   (0.56, 0.56, 0.58))


# ───────────────────────────── helpers ─────────────────────────────

def _timing(*points):
    import Quartz

    return Quartz.CAMediaTimingFunction.functionWithControlPoints____(*points)


def _after(seconds, callback):
    import AppKit

    AppKit.NSTimer.scheduledTimerWithTimeInterval_repeats_block_(seconds, False, lambda timer: callback())


def _white(alpha):
    import AppKit

    return AppKit.NSColor.colorWithWhite_alpha_(1.0, alpha)


def _classes():
    if "target" in _state:
        return _state
    import AppKit
    import objc

    class Target(AppKit.NSObject):
        def act_(self, sender):
            callback = _actions.get(int(sender.tag()))
            if callback is not None:
                callback(sender)

    class Flipped(AppKit.NSView):
        def isFlipped(self):
            return True

    class Row(AppKit.NSView):
        def initWithFrame_(self, frame):
            self = objc.super(Row, self).initWithFrame_(frame)
            if self is not None:
                self.setWantsLayer_(True)
                self.on_click = None
                self.addTrackingArea_(AppKit.NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
                    AppKit.NSZeroRect, AppKit.NSTrackingMouseEnteredAndExited | AppKit.NSTrackingActiveAlways
                    | AppKit.NSTrackingInVisibleRect, self, None))
            return self

        def isFlipped(self):
            return True

        def acceptsFirstMouse_(self, event):
            return True

        def mouseEntered_(self, event):
            if self.on_click is not None:
                self.layer().setBackgroundColor_(_white(0.06).CGColor())

        def mouseExited_(self, event):
            self.layer().setBackgroundColor_(None)

        def mouseDown_(self, event):
            if self.on_click is not None:
                self.on_click()

    class Panel(AppKit.NSPanel):
        def canBecomeKeyWindow(self):
            return True

        def cancelOperation_(self, sender):
            close()

    _state.update(target=Target, flipped=Flipped, row=Row, panel=Panel)
    return _state


def flipped(x, y, w, h):
    import AppKit

    return _state["flipped"].alloc().initWithFrame_(AppKit.NSMakeRect(x, y, w, h))


def bind(control, callback):
    _counter[0] += 1
    control.setTag_(_counter[0])
    _actions[_counter[0]] = callback
    control.setTarget_(_state["target_obj"])
    control.setAction_("act:")
    return control


def label(text, x, y, w, h, size=13, weight=None, alpha=1.0, align=None, lines=1):
    import AppKit

    field = AppKit.NSTextField.labelWithString_(text)
    field.setFrame_(AppKit.NSMakeRect(x, y, w, h))
    field.setFont_(AppKit.NSFont.systemFontOfSize_weight_(size, weight if weight is not None else AppKit.NSFontWeightRegular))
    field.setTextColor_(_white(0.95 * alpha))
    if align is not None:
        field.setAlignment_(align)
    if lines > 1:
        field.setLineBreakMode_(AppKit.NSLineBreakByWordWrapping)
        field.cell().setWraps_(True)
        field.cell().setTruncatesLastVisibleLine_(True)
    else:
        field.setLineBreakMode_(AppKit.NSLineBreakByTruncatingTail)
    field.setMaximumNumberOfLines_(lines)
    return field


def symbol(name, size, colour, x=0, y=0, box=None, weight=None):
    import AppKit

    image = AppKit.NSImage.imageWithSystemSymbolName_accessibilityDescription_(name, None)
    view = AppKit.NSImageView.alloc().initWithFrame_(AppKit.NSMakeRect(x, y, box or size + 6, box or size + 6))
    if image is not None:
        view.setImage_(image.imageWithSymbolConfiguration_(AppKit.NSImageSymbolConfiguration.configurationWithPointSize_weight_(
            size, weight if weight is not None else AppKit.NSFontWeightSemibold)))
    view.setContentTintColor_(colour)
    return view


def tile(symbol_name, rgb, size=22):
    import AppKit
    import Quartz

    r, g, b = rgb
    view = AppKit.NSView.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, size, size))
    view.setWantsLayer_(True)
    gradient = Quartz.CAGradientLayer.layer()
    gradient.setFrame_(((0, 0), (size, size)))
    gradient.setCornerRadius_(size * 0.27)
    gradient.setColors_([AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(r * 0.92, g * 0.92, b * 0.92, 1).CGColor(),
                         AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(min(1, r + .08), min(1, g + .08), min(1, b + .08), 1).CGColor()])
    view.layer().addSublayer_(gradient)
    view.addSubview_(symbol(symbol_name, size * 0.52, AppKit.NSColor.whiteColor(), 0, 0, size))
    return view


def app_image(bundle, size):
    import AppKit

    workspace = AppKit.NSWorkspace.sharedWorkspace()
    url = workspace.URLForApplicationWithBundleIdentifier_(bundle)
    if url is None:
        return None
    image = workspace.iconForFile_(url.path())
    image.setSize_((size, size))
    return image


def pin_choices(dm):
    """(bundle, name) of apps to pin: the ones running now plus installed messengers, browsers and editors."""
    import AppKit

    workspace = AppKit.NSWorkspace.sharedWorkspace()
    found = {}
    for app in workspace.runningApplications():
        bundle = app.bundleIdentifier()
        if bundle and bundle != dm.OWN_BUNDLE and app.activationPolicy() == AppKit.NSApplicationActivationPolicyRegular:
            found[bundle] = app.localizedName()
    for bundle in PIN_APPS:
        if bundle not in found:
            url = workspace.URLForApplicationWithBundleIdentifier_(bundle)
            if url is not None:
                found[bundle] = AppKit.NSFileManager.defaultManager().displayNameAtPath_(url.path()).replace(".app", "")
    if dm.pinned.bundle and dm.pinned.bundle not in found:
        found[dm.pinned.bundle] = dm.pinned.name
    found = {b: n.replace("\u200e", "").strip() for b, n in found.items()}
    return sorted(found.items(), key=lambda item: item[1].lower())


def app_icon(bundles, size):
    import AppKit

    if not bundles:
        return None
    workspace = AppKit.NSWorkspace.sharedWorkspace()
    url = next((u for u in (workspace.URLForApplicationWithBundleIdentifier_(b)
                            for b in (bundles if isinstance(bundles, tuple) else (bundles,))) if u is not None), None)
    if url is None:
        return None
    view = AppKit.NSImageView.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, size, size))
    view.setImage_(workspace.iconForFile_(url.path()))
    return view


# Monogram colours for providers that have no Mac app to borrow an icon from.
BRAND = {"grok": ((0.08, 0.08, 0.09), "x"), "mistral": ((0.98, 0.44, 0.08), "M"),
         "deepseek": ((0.30, 0.42, 0.99), "D"), "groq": ((0.96, 0.33, 0.20), "G"),
         "openrouter": ((0.40, 0.45, 0.55), "O"), "claude": ((0.85, 0.47, 0.34), "A"),
         "chatgpt": ((0.06, 0.64, 0.50), "O")}


def _gemini_image(size):
    """The four-pointed Gemini sparkle with its blue-to-violet gradient."""
    import AppKit

    def draw(rect):
        w = rect.size.width
        AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(0.97, 0.97, 0.98, 1).setFill()
        AppKit.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, w * 0.24, w * 0.24).fill()
        c, r, k = w / 2, w * 0.36, w * 0.05
        path = AppKit.NSBezierPath.bezierPath()
        points = ((c, c + r), (c + r, c), (c, c - r), (c - r, c))
        path.moveToPoint_(points[0])
        for index in range(4):
            x0, y0 = points[index]
            x1, y1 = points[(index + 1) % 4]
            # bow each side towards the centre, but not to a point, so the star keeps a body
            mx, my = c + ((x0 + x1) / 2 - c) * 0.18, c + ((y0 + y1) / 2 - c) * 0.18
            path.curveToPoint_controlPoint1_controlPoint2_((x1, y1), (mx + (x0 - c) * 0.0 + k * 0, my), (mx, my))
        path.closePath()
        gradient = AppKit.NSGradient.alloc().initWithColors_([
            AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(0.26, 0.52, 0.96, 1),
            AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(0.61, 0.45, 0.80, 1),
            AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(0.85, 0.40, 0.44, 1)])
        gradient.drawInBezierPath_angle_(path, -45)
        return True

    return AppKit.NSImage.imageWithSize_flipped_drawingHandler_((size, size), False, draw)


def _monogram_image(rgb, letter, size):
    import AppKit

    def draw(rect):
        AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(*rgb, 1).setFill()
        AppKit.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, size * 0.26, size * 0.26).fill()
        font = AppKit.NSFont.systemFontOfSize_weight_(size * 0.56, AppKit.NSFontWeightBold)
        attrs = {AppKit.NSFontAttributeName: font, AppKit.NSForegroundColorAttributeName: AppKit.NSColor.whiteColor()}
        text = AppKit.NSAttributedString.alloc().initWithString_attributes_(letter, attrs)
        box = text.size()
        text.drawAtPoint_(((size - box.width) / 2, (size - box.height) / 2))
        return True

    return AppKit.NSImage.imageWithSize_flipped_drawingHandler_((size, size), False, draw)


LOGO_FILES = {"local": "qwen", "gemini": "gemini", "grok": "grok", "mistral": "mistral", "deepseek": "deepseek",
              "groq": "groq", "openrouter": "openrouter"}


def _logo_file_image(name, size):
    """A bundled logo, clipped to the same rounded square as app icons."""
    import AppKit

    source = AppKit.NSImage.alloc().initWithContentsOfFile_(_state["dm"].resource_path(f"logo/{name}.png"))
    if source is None:
        return None

    def draw(rect):
        if name == "gemini":   # a bare mark: give it a light tile
            AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(0.97, 0.97, 0.98, 1).setFill()
            AppKit.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, size * 0.24, size * 0.24).fill()
        AppKit.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, size * 0.24, size * 0.24).addClip()
        source.drawInRect_(rect)
        return True

    return AppKit.NSImage.imageWithSize_flipped_drawingHandler_((size, size), False, draw)


def provider_image(provider, size=16):
    """NSImage logo of a provider: the vendor's Mac app icon when installed, else a drawn mark."""
    import AppKit

    if provider in LOGO_FILES:
        image = _logo_file_image(LOGO_FILES[provider], size)
        if image is not None:
            return image
    if provider == "gemini":
        return _gemini_image(size)
    for bundle in VENDOR_APPS.get(provider, ()):
        image = app_image(bundle, size)
        if image is not None:
            return image
    rgb, letter = BRAND.get(provider, ((0.4, 0.4, 0.45), provider[:1].upper()))
    return _monogram_image(rgb, letter, size)


def image_view(image, size):
    import AppKit

    view = AppKit.NSImageView.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, size, size))
    view.setImage_(image)
    view.setImageScaling_(AppKit.NSImageScaleProportionallyUpOrDown)
    return view


def model_icon(key, size=24):
    import AppKit

    if key.startswith("qwen"):
        image = AppKit.NSImage.alloc().initWithContentsOfFile_(_state["dm"].resource_path("logo/qwen.png"))
        if image is not None:
            view = AppKit.NSImageView.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, size, size))
            view.setImage_(image)
            view.setImageScaling_(AppKit.NSImageScaleProportionallyUpOrDown)
            return view
    if key.startswith("gemini"):
        return image_view(provider_image("gemini", size), size)
    prefix = next((k for k in VENDOR_APPS if key.startswith(k)), None)
    icon = app_icon(VENDOR_APPS.get(prefix), size + 2) if prefix else None
    return icon if icon is not None else tile("waveform", BLUE, size - 2)


def group_box(x, y, w, h):
    view = flipped(x, y, w, h)
    view.setWantsLayer_(True)
    view.layer().setCornerRadius_(10)
    view.layer().setBackgroundColor_(_white(0.055).CGColor())
    view.layer().setBorderWidth_(0.5)
    view.layer().setBorderColor_(_white(0.10).CGColor())
    view.layer().setMasksToBounds_(True)
    return view


def hairline(x, y, w):
    import AppKit

    line = AppKit.NSView.alloc().initWithFrame_(AppKit.NSMakeRect(x, y, w, 0.5))
    line.setWantsLayer_(True)
    line.layer().setBackgroundColor_(_white(0.10).CGColor())
    return line


def sized(view, w, h):
    import AppKit

    view.setFrame_(AppKit.NSMakeRect(0, 0, w, h))
    return view


def switch(on, callback):
    import AppKit

    control = AppKit.NSSwitch.alloc().init()
    control.setControlSize_(AppKit.NSControlSizeMini)
    control.setState_(1 if on else 0)
    bind(control, lambda sender: callback(bool(sender.state())))
    return sized(control, 30, 18)


def popup(items, index, callback, w=130):
    import AppKit

    control = AppKit.NSPopUpButton.alloc().initWithFrame_pullsDown_(AppKit.NSMakeRect(0, 0, w, 22), False)
    control.setBordered_(False)
    control.setControlSize_(AppKit.NSControlSizeSmall)
    control.setFont_(AppKit.NSFont.systemFontOfSize_(12.5))
    control.addItemsWithTitles_(items)
    control.selectItemAtIndex_(index)
    control.setAlignment_(AppKit.NSTextAlignmentRight)
    bind(control, callback)
    return control


def hotkey_popup(dm, controller, keys, extended=False):
    """Preset hotkeys plus "Record…", which waits for the keys you press and release."""
    table = dm.EXT_HOTKEYS if extended else dm.HOTKEYS
    current = (lambda: controller.ext_choice) if extended else (lambda: controller.hotkey_choice)
    choose = controller.choose_ext_hotkey if extended else controller.choose_hotkey
    keys = list(table)
    names = [t(table[k][0]) if k != "custom" else table[k][0] for k in keys]
    control = popup(names + [t("Record your own…")], keys.index(current()), None, w=150)

    def chosen(sender):
        index = sender.indexOfSelectedItem()
        if index < len(keys):
            choose(keys[index])
            return
        sender.setTitle_(t("Press keys…"))

        def done():
            from PyObjCTools import AppHelper

            def refresh():
                sender.removeAllItems()
                fresh = list(table)
                sender.addItemsWithTitles_([t(table[k][0]) if k != "custom" else table[k][0]
                                            for k in fresh] + [t("Record your own…")])
                sender.selectItemAtIndex_(fresh.index(current()))
                keys[:] = fresh
            AppHelper.callAfter(refresh)

        controller.record_hotkey(done, extended)

    bind(control, chosen)
    return control


class Page:
    """Top-down list of grouped rows, 12 pt side margins."""

    def __init__(self, width):
        self.view = flipped(0, 0, width, 2000)
        self.w, self.inner, self.y = width, width - 24, 4

    def caption(self, text):
        import AppKit

        self.view.addSubview_(label(text.upper(), 16, self.y, self.inner, 13, 10.5, AppKit.NSFontWeightSemibold, 0.4))
        self.y += 17

    def note(self, text, warn=False):
        """A small line under a group; amber when something needs doing."""
        import AppKit

        self.y -= 6
        line = label(text, 18, self.y, self.inner - 12, 28, 10.5, alpha=1.0 if warn else 0.45, lines=2)
        if warn:
            line.setTextColor_(AppKit.NSColor.systemOrangeColor())
        self.view.addSubview_(line)
        self.y += 34

    def group(self, rows, height=38):
        """rows: (icon or None, title, subtitle or None, accessory or None, on_click or None)."""
        import AppKit

        box = group_box(12, self.y, self.inner, height * len(rows))
        for index, (icon, title, subtitle, accessory, on_click) in enumerate(rows):
            row = _state["row"].alloc().initWithFrame_(AppKit.NSMakeRect(0, index * height, self.inner, height))
            row.on_click = on_click
            text_x = 10
            if icon is not None:
                size = icon.frame().size
                icon.setFrame_(AppKit.NSMakeRect(10 + (22 - size.width) / 2, (height - size.height) / 2, size.width, size.height))
                row.addSubview_(icon)
                text_x = 42
            right = (accessory.frame().size.width + 18) if accessory is not None else 14
            if subtitle:
                row.addSubview_(label(title, text_x, height / 2 - 15, self.inner - text_x - right, 16, 13))
                row.addSubview_(label(subtitle, text_x, height / 2 + 1, self.inner - text_x - right, 14, 10.5, alpha=0.5))
            else:
                row.addSubview_(label(title, text_x, height / 2 - 8, self.inner - text_x - right, 17, 13))
            if accessory is not None:
                size = accessory.frame().size
                accessory.setFrame_(AppKit.NSMakeRect(self.inner - size.width - 10, (height - size.height) / 2, size.width, size.height))
                row.addSubview_(accessory)
            box.addSubview_(row)
            if index:
                box.addSubview_(hairline(text_x, index * height, self.inner - text_x))
        self.view.addSubview_(box)
        self.y += height * len(rows) + 12

    def finish(self, min_height):
        import AppKit

        self.view.setFrame_(AppKit.NSMakeRect(0, 0, self.w, max(self.y + 4, min_height)))
        return self.view


def value(text):
    import AppKit

    return label(text, 0, 0, 120, 17, 12.5, alpha=0.55, align=AppKit.NSTextAlignmentRight)


# ───────────────────────────── tabs ─────────────────────────────

def page_general(dm, controller, width, height):
    page = Page(width)
    choices = list(dm.LANG_CHOICES)
    page.group([
        (tile("globe", PURPLE), t("Translate to"), None,
         popup([t(dm.LANG_TITLES[c]).replace("→ ", "") for c in choices],
               choices.index(controller.choice) if controller.choice in choices else 0,
               lambda s: controller.choose_language(choices[s.indexOfSelectedItem()])), None),
        (tile("scissors", BLUE), t("Shorten"), None,
         popup([t(v) for v in dm.SHORTEN_MODES.values()], list(dm.SHORTEN_MODES).index(dm._shorten["mode"]),
               lambda s: controller.set_shorten(list(dm.SHORTEN_MODES)[s.indexOfSelectedItem()]), 150), None),
        (tile("speaker.wave.2.fill", ORANGE), t("Duck sound"), None,
         switch(controller.ducker.enabled, controller.ducker.set_enabled), None)])
    found = dm.list_mic_sources(refresh=not controller.recording)
    names = [t("System default")] + [source["name"] for source in (found[0] if found else [])]
    keys = list(dm.HOTKEYS)
    apps = pin_choices(dm)

    def picked(sender):
        index = sender.indexOfSelectedItem()
        if index == 0:
            controller.unpin_app()
        else:
            controller.pin_app(*apps[index - 1])
        reload()

    current = next((i + 1 for i, (b, _n) in enumerate(apps) if b == dm.pinned.bundle), 0)
    pin_popup = popup([t("Active app")] + [name for _b, name in apps], current, picked, 150)
    for index, (bundle_id, _name) in enumerate(apps):
        icon = app_image(bundle_id, 16)
        if icon is not None:
            pin_popup.itemAtIndex_(index + 1).setImage_(icon)
    page.group([
        (tile("mic.fill", RED), t("Microphone"), None,
         popup(names, names.index(controller.mic_choice) if controller.mic_choice in names else 0,
               lambda s: controller.choose_mic(None if s.indexOfSelectedItem() == 0 else names[s.indexOfSelectedItem()])),
         None),
        (tile("keyboard.fill", GRAY), t("Hotkey"), None,
         hotkey_popup(dm, controller, keys), None),
        (tile("waveform", BLUE), t("Extended recording"), None,
         hotkey_popup(dm, controller, keys, extended=True), None),
        (app_icon(dm.pinned.bundle, 24) or tile("pin.fill", ORANGE), t("Type into"), None, pin_popup, None)])
    extras_section(page, dm, controller)
    pill = getattr(controller, "pill", None)
    if pill is not None:
        import AppKit

        shapes = list(dm.PILL_SHAPES)
        centre = AppKit.NSButton.buttonWithTitle_target_action_(t("Center"), None, None)
        centre.setControlSize_(AppKit.NSControlSizeSmall)
        centre.setBezelStyle_(AppKit.NSBezelStyleRounded)
        centre.sizeToFit()
        bind(centre, lambda s: pill.center())
        page.caption(t("Capsule"))
        page.group([
            (tile("capsule.fill", GRAY), t("Shape"), None,
             popup([t(v[0]) for v in dm.PILL_SHAPES.values()], shapes.index(pill.shape),
                   lambda s: pill.set_shape(shapes[s.indexOfSelectedItem()]), 150), None),
            (tile("arrow.up.and.down.and.arrow.left.and.right", GRAY), t("Position"), t("Drag the capsule to move it"),
             centre, None)])
    return page.finish(height)


def text_field(text, placeholder, on_done, w=150):
    import AppKit

    field = AppKit.NSTextField.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, w, 22))
    field.setStringValue_(text)
    field.setPlaceholderString_(placeholder)
    field.setControlSize_(AppKit.NSControlSizeSmall)
    field.setFont_(AppKit.NSFont.systemFontOfSize_(12))
    field.setBezelStyle_(AppKit.NSTextFieldRoundedBezel)
    bind(field, lambda f: on_done(f.stringValue()))
    return field


def extras_section(page, dm, controller):
    import AppKit

    def set_style(value):
        words = value.split()[:3]
        dm.save_extra("style", " ".join(words))
        threading_sync()

    def threading_sync():
        import threading
        threading.Thread(target=dm.sync_translator, args=(controller.choice,), daemon=True).start()

    choices = list(dm.LANG_CHOICES)
    names = ["—"] + [t("Off") if c == "off" else c[3:].upper() for c in choices]
    cycle = list(dm._extras["lang_cycle"]) + [None] * 3
    box = AppKit.NSView.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, 162, 22))

    def picked(slot):
        def done(sender):
            index = sender.indexOfSelectedItem()
            current = (list(dm._extras["lang_cycle"]) + [None] * 3)[:3]
            current[slot] = choices[index - 1] if index else None
            dm.save_extra("lang_cycle", [c for c in current if c])
        return done

    for slot in range(3):
        button = popup(names, choices.index(cycle[slot]) + 1 if cycle[slot] in choices else 0, picked(slot), 52)
        button.setFrame_(AppKit.NSMakeRect(slot * 55, 0, 52, 22))
        box.addSubview_(button)
    page.caption(t("Text"))
    page.group([
        (tile("paintbrush.fill", PURPLE), t("Style"), t("Up to 3 words, any language"),
         text_field(dm._extras["style"], t("e.g. polite formal"), set_style, 118), None),
        (tile("character.bubble.fill", BLUE), "2× Ctrl", None, box, None),
        (tile("paperplane.fill", GREEN), t("\"Dictate it\" sends"), None,
         switch(dm._extras["send_command"], lambda on: dm.save_extra("send_command", bool(on))), None)])
    page.note(t("Double Ctrl switches between these languages. Ctrl+Option+V pastes the last text again."))
    entries = dm.load_dictionary()
    lines = "\n".join(f"{k} = {v}" for k, v in entries.items())
    page.caption(t("Dictionary"))
    scroll = AppKit.NSScrollView.alloc().initWithFrame_(AppKit.NSMakeRect(12, page.y, page.inner, 70))
    scroll.setHasVerticalScroller_(True)
    scroll.setBorderType_(AppKit.NSNoBorder)
    scroll.setDrawsBackground_(False)
    view = AppKit.NSTextView.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, page.inner, 70))
    view.setString_(lines)
    view.setFont_(AppKit.NSFont.monospacedSystemFontOfSize_weight_(11, AppKit.NSFontWeightRegular))
    view.setDrawsBackground_(True)
    view.setBackgroundColor_(_white(0.06))
    view.setTextColor_(_white(0.85))
    view.setAutomaticQuoteSubstitutionEnabled_(False)
    view.setAutomaticDashSubstitutionEnabled_(False)
    scroll.setDocumentView_(view)
    scroll.setWantsLayer_(True)
    scroll.layer().setCornerRadius_(8)
    page.view.addSubview_(scroll)
    _state["dictionary_view"] = view
    page.y += 76
    save = AppKit.NSButton.buttonWithTitle_target_action_(t("Save"), None, None)
    save.setControlSize_(AppKit.NSControlSizeSmall)
    save.sizeToFit()
    save.setFrameOrigin_((page.w - 12 - save.frame().size.width, page.y))

    def store(sender):
        entries = {}
        for line in view.string().splitlines():
            if "=" in line:
                wrong, right = line.split("=", 1)
                if wrong.strip():
                    entries[wrong.strip()] = right.strip()
        dm.save_dictionary(entries)
        flash(t("Saved"))

    bind(save, store)
    page.view.addSubview_(save)
    page.view.addSubview_(label(t("One per line: heard = wanted"), 16, page.y + 3, page.inner - 80, 14, 10.5, alpha=0.45))
    page.y += 30


def ring_layer(cx, cy, radius, width, fraction, rgb):
    import Quartz

    group = Quartz.CALayer.layer()
    for value, alpha in ((1.0, 0.18), (max(0.0, min(1.0, fraction)), 1.0)):
        shape = Quartz.CAShapeLayer.layer()
        path = Quartz.CGPathCreateMutable()
        Quartz.CGPathAddArc(path, None, cx, cy, radius, -1.5708, -1.5708 + 6.28318, False)
        shape.setPath_(path)
        shape.setFillColor_(None)
        shape.setStrokeColor_(Quartz.CGColorCreateGenericRGB(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, alpha))
        shape.setLineWidth_(width)
        shape.setLineCap_(Quartz.kCALineCapRound)
        shape.setStrokeEnd_(value if value > 0 else 0.0001)
        group.addSublayer_(shape)
    return group


def short_number(n):
    for size, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if n >= size:
            value = n / size
            return (f"{value:.1f}".rstrip("0").rstrip(".") if value < 100 else f"{value:.0f}") + suffix
    return str(int(n))


DAY_GOAL, WEEK_GOAL = 1_000, 5_000


def page_stats(dm, controller, width, height):
    import AppKit

    page = Page(width)
    data = dm.stats.summary()
    rings = (("today", data["today"] / DAY_GOAL, (255, 55, 95), t("Today"), f"{short_number(data['today'])} / {short_number(DAY_GOAL)}"),
             ("week", data["week"] / WEEK_GOAL, (160, 230, 50), t("Week"), f"{short_number(data['week'])} / {short_number(WEEK_GOAL)}"),
             ("goal", (data["words"] - data["previous"]) / max(1, data["goal"] - data["previous"]), (60, 210, 230),
              t("Next trophy"), f"{short_number(data['words'])} / {short_number(data['goal'])}"))
    box = flipped(12, page.y, page.inner, 132)
    box.setWantsLayer_(True)
    size = 124
    for index, (_key, fraction, rgb, _title, _value) in enumerate(rings):
        box.layer().addSublayer_(ring_layer(10 + size / 2, 66, size / 2 - 8 - index * 17, 13, fraction, rgb))
    for index, (_key, _fraction, rgb, title, value_text) in enumerate(rings):
        y = 22 + index * 34
        name = label(title, size + 24, y, page.inner - size - 30, 14, 11, AppKit.NSFontWeightSemibold)
        name.setTextColor_(AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 1))
        box.addSubview_(name)
        box.addSubview_(label(value_text, size + 24, y + 14, page.inner - size - 30, 16, 13, AppKit.NSFontWeightBold))
    page.view.addSubview_(box)
    page.y += 140
    minutes = data["saved"] / 60
    saved = f"{minutes / 60:.1f} h" if minutes >= 90 else f"{minutes:.0f} min"
    page.group([
        (tile("text.word.spacing", BLUE), t("Words"), None, value(f"{data['words']:,}".replace(",", " ")), None),
        (tile("clock.fill", ORANGE), t("Time saved"), t("vs typing, 40 wpm"), value(saved), None),
        (tile("flame.fill", RED), t("Streak"), None, value(t("{n} days", n=data["streak"])), None)])
    page.caption(t("Last 7 days"))
    chart = flipped(12, page.y, page.inner, 56)
    top = max(1, max(data["last7"]))
    bar_w = (page.inner - 6 * 8) / 7
    for index, words in enumerate(data["last7"]):
        h = max(3, 44 * words / top)
        bar = AppKit.NSView.alloc().initWithFrame_(AppKit.NSMakeRect(index * (bar_w + 8), 48 - h, bar_w, h))
        bar.setWantsLayer_(True)
        bar.layer().setCornerRadius_(3)
        bar.layer().setBackgroundColor_((AppKit.NSColor.systemBlueColor() if index == 6 else _white(0.25)).CGColor())
        chart.addSubview_(bar)
    page.view.addSubview_(chart)
    page.y += 64
    page.caption(t("Trophies"))
    shelf = flipped(12, page.y, page.inner, 52)
    step = page.inner / len(dm.GOALS)
    for index, goal in enumerate(dm.GOALS):
        won = goal in data["trophies"]
        icon = symbol("trophy.fill" if won else "trophy", 18,
                      AppKit.NSColor.systemYellowColor() if won else _white(0.25),
                      x=index * step + (step - 24) / 2, y=0, box=24)
        shelf.addSubview_(icon)
        shelf.addSubview_(label(short_number(goal), index * step, 28, step, 14, 10.5,
                                AppKit.NSFontWeightSemibold, 1.0 if won else 0.4, AppKit.NSTextAlignmentCenter))
    page.view.addSubview_(shelf)
    page.y += 60
    return page.finish(height)


def page_models(dm, controller, width, height):
    page = Page(width)
    page.caption(t("Recognition"))
    keys = list(dm.WHISPER_MODELS)
    names = [t(name).split(" (")[0].replace("Whisper ", "") + " · " + t(size) + ("" if dm.model_cached(repo) else " ↓")
             for name, repo, size in dm.WHISPER_MODELS.values()]
    whisper = popup(names, keys.index(controller.whisper_choice),
                    lambda s: (controller.choose_whisper(keys[s.indexOfSelectedItem()]), reload()), w=170)
    page.group([(model_icon("turbo"), t("Model"), None, whisper, None)])
    translation_section(page, dm, controller)
    return page.finish(height)


def translation_section(page, dm, controller):
    """Provider → model → connection (your account or API key), three compact rows."""
    import AppKit

    page.caption(t("Translation"))
    current = controller.translate_choice
    provider = current.split("/")[0] if "/" in current else "local"
    providers = ["local"] + list(dm.PROVIDERS)
    titles = [t("On this Mac")] + [dm.PROVIDERS[p]["title"] for p in providers[1:]]
    if provider == "local":
        models = [(k, t(v[0])) for k, v in dm.TRANSLATE_MODELS.items() if not dm.is_cloud(v[1])]
    else:
        models = [(f"{provider}/{m}", label) for m, label in dm.PROVIDERS[provider]["models"]]

    def pick_provider(sender):
        chosen = providers[sender.indexOfSelectedItem()]
        if chosen == provider:
            return
        first = next(k for k, v in dm.TRANSLATE_MODELS.items() if not dm.is_cloud(v[1])) if chosen == "local" \
            else f"{chosen}/{dm.PROVIDERS[chosen]['models'][0][0]}"
        controller.choose_translate_model(first)
        reload()

    provider_popup = popup(titles, providers.index(provider), pick_provider, w=150)
    for index, name in enumerate(providers):
        provider_popup.itemAtIndex_(index).setImage_(provider_image(name, 16))
    # the row icon already shows the logo: the button itself shows only the name
    shown = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(titles[providers.index(provider)], None, "")
    provider_popup.cell().setUsesItemFromMenu_(False)
    provider_popup.cell().setMenuItem_(shown)
    keys = [k for k, _ in models]
    model_popup = popup([label for _, label in models], keys.index(current) if current in keys else 0,
                        lambda s: (controller.choose_translate_model(keys[s.indexOfSelectedItem()]), reload()), w=150)
    rows = [(image_view(provider_image(provider, 22), 24), t("Provider"), None, provider_popup, None),
            (tile("cpu", GRAY), t("Model"), None, model_popup, None)]
    if provider != "local":
        info = dm.PROVIDERS[provider]
        via = dm.provider_via(provider)
        if info["cli"] and info["api"]:
            choices = ["cli", "api"]
            rows.append((tile("person.crop.circle.fill" if via == "cli" else "key.fill", BLUE), t("Access"), None,
                         popup([t("Your account"), t("API key")], choices.index(via),
                               lambda s: (controller.set_via(provider, choices[s.indexOfSelectedItem()]), reload()),
                               w=150), None))
        if via == "api":
            rows.append(key_row(dm, controller, info["api"]))
            page.group(rows)
            saved = dm.api_key(info["api"]) is not None
            page.note(t("Saved in Keychain") if saved else t("Get a key: {page}", page=dm.API_KEY_PAGES.get(info["api"], "")),
                      warn=not saved)
            return
        else:
            installed = dm.find_cli(info["cli"]) is not None
            note = t("Signed in through the {tool} app", tool=info["cli"]) if installed else t("Install: {hint}",
                                                                                                    hint=dm.CLI_INSTALL_HINT.get(info["cli"], info["cli"]))
            page.group(rows)
            page.note(note, warn=not installed)
            return
    page.group(rows)


def key_row(dm, controller, kind):
    import AppKit

    saved = dm.api_key(kind) is not None
    field = AppKit.NSSecureTextField.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, 140, 22))
    field.setPlaceholderString_("•••• " + t("saved") if saved else t("Paste key"))
    field.setFont_(AppKit.NSFont.systemFontOfSize_(12))
    field.setBezelStyle_(AppKit.NSTextFieldRoundedBezel)
    field.setFocusRingType_(AppKit.NSFocusRingTypeNone)

    def save(sender):
        if not sender.stringValue().strip():
            return
        if controller.save_api_key(kind, sender.stringValue()):
            sender.setStringValue_("")
            reload()

    bind(field, save)
    return (tile("key.fill", ORANGE), t("API key"), None, field, None)


def checkmark(animate):
    """A checkmark stroke; a new choice draws it in from the left."""
    import AppKit
    import Quartz

    view = flipped(0, 0, 16, 16)
    view.setWantsLayer_(True)
    path = Quartz.CGPathCreateMutable()
    Quartz.CGPathMoveToPoint(path, None, 2.5, 8.5)
    Quartz.CGPathAddLineToPoint(path, None, 6.5, 12.5)
    Quartz.CGPathAddLineToPoint(path, None, 13.5, 3.5)
    shape = Quartz.CAShapeLayer.layer()
    shape.setPath_(path)
    shape.setFillColor_(None)
    shape.setStrokeColor_(AppKit.NSColor.controlAccentColor().CGColor())
    shape.setLineWidth_(2.2)
    shape.setLineCap_(Quartz.kCALineCapRound)
    shape.setLineJoin_(Quartz.kCALineJoinRound)
    shape.setFrame_(((0, 0), (16, 16)))
    view.layer().addSublayer_(shape)
    if animate:
        draw = Quartz.CABasicAnimation.animationWithKeyPath_("strokeEnd")
        draw.setFromValue_(0.0)
        draw.setToValue_(1.0)
        draw.setDuration_(0.32)
        draw.setTimingFunction_(_timing(0.4, 0.0, 0.2, 1.0))
        shape.addAnimation_forKey_(draw, "draw")
    return view


def relative_time(stamp):
    seconds = max(0, time.time() - stamp)
    if seconds < 60:
        return t("just now")
    if seconds < 3600:
        return t("{n} min ago", n=int(seconds // 60))
    if seconds < 86400:
        return t("{n} h ago", n=int(seconds // 3600))
    return time.strftime("%d.%m %H:%M", time.localtime(stamp))


def page_history(dm, controller, width, height):
    import AppKit

    page = Page(width)
    search = AppKit.NSSearchField.alloc().initWithFrame_(AppKit.NSMakeRect(12, page.y, page.inner, 24))
    search.setControlSize_(AppKit.NSControlSizeSmall)
    search.setPlaceholderString_(t("Search the last 100 texts"))
    search.setStringValue_(_state.get("query", ""))
    search.setSendsSearchStringImmediately_(True)

    def searched(sender):
        _state["query"] = sender.stringValue()
        reload(focus_search=True)

    bind(search, searched)
    page.view.addSubview_(search)
    _state["search"] = search
    page.y += 34
    entries = dm.history.search(_state.get("query", ""))
    if not entries:
        page.view.addSubview_(label(t("Nothing found") if _state.get("query") else t("Dictated texts appear here"),
                                    0, page.y + 40, width, 17, 12.5, alpha=0.45, align=AppKit.NSTextAlignmentCenter))
        return page.finish(height)
    rows = [(None, entry["text"].replace("\n", " "),
             relative_time(entry["time"]) + (" · " + entry["app"] if entry.get("app") else ""), None,
             lambda e=entry: (controller.copy_history(e), flash(t("Copied"))))
            for entry in entries]
    page.group(rows, 44)
    return page.finish(height)


TABS = (("General", page_general), ("Models", page_models), ("History", page_history), ("Stats", page_stats))


# ───────────────────────────── window ─────────────────────────────

def reload(focus_search=False):
    if _state.get("window") is None:
        return
    scroll = _state["scroll"]
    show_tab(_state.get("tab", 0), keep=scroll.contentView().bounds().origin.y)
    search = _state.get("search")
    if focus_search and search is not None:
        _state["window"].makeFirstResponder_(search)
        editor = search.currentEditor()
        if editor is not None:
            editor.setSelectedRange_((len(search.stringValue()), 0))


def show_tab(index, keep=0):
    scroll = _state["scroll"]
    _state["tab"] = index
    view = TABS[index][1](_state["dm"], _state["controller"], WIDTH, scroll.contentSize().height)
    scroll.setDocumentView_(view)
    scroll.contentView().scrollToPoint_((0, keep))
    scroll.reflectScrolledClipView_(scroll.contentView())


def flash(text):
    note = _state.get("note")
    if note is None:
        return
    note.setStringValue_(text)
    serial = _state["note_serial"] = _state.get("note_serial", 0) + 1
    _after(1.4, lambda: note.setStringValue_("") if _state.get("note_serial") == serial else None)


def open_github(sender=None):
    import AppKit

    AppKit.NSWorkspace.sharedWorkspace().openURL_(AppKit.NSURL.URLWithString_(GITHUB_URL))
    close()


def logo_view():
    """The capsule's own waveform as the window's logo."""
    import AppKit

    box = AppKit.NSView.alloc().initWithFrame_(AppKit.NSMakeRect(14, 13, 24, 24))
    box.setWantsLayer_(True)
    box.layer().setCornerRadius_(6)
    box.layer().setBackgroundColor_(_white(0.08).CGColor())
    box.layer().setBorderWidth_(0.5)
    box.layer().setBorderColor_(_white(0.12).CGColor())
    for index, height in enumerate((6, 12, 8, 14, 7)):
        bar = AppKit.NSView.alloc().initWithFrame_(AppKit.NSMakeRect(5 + index * 3.2, 12 - height / 2, 2, height))
        bar.setWantsLayer_(True)
        bar.layer().setCornerRadius_(1)
        bar.layer().setBackgroundColor_(AppKit.NSColor.systemRedColor().CGColor())
        box.addSubview_(bar)
    return box


def build(dm, controller):
    import AppKit
    import Quartz

    classes = _classes()
    _state["target_obj"] = classes["target"].alloc().init()
    _state.update(dm=dm, controller=controller)
    panel = classes["panel"].alloc().initWithContentRect_styleMask_backing_defer_(
        AppKit.NSMakeRect(0, 0, WIDTH, HEIGHT),
        AppKit.NSWindowStyleMaskBorderless | AppKit.NSWindowStyleMaskNonactivatingPanel, AppKit.NSBackingStoreBuffered, False)
    panel.setOpaque_(False)
    panel.setBackgroundColor_(AppKit.NSColor.clearColor())
    panel.setHasShadow_(False)      # the shape draws its own shadow; a window shadow drew square corners
    panel.setLevel_(AppKit.NSStatusWindowLevel)
    panel.setReleasedWhenClosed_(False)
    panel.setHidesOnDeactivate_(False)
    panel.setAppearance_(AppKit.NSAppearance.appearanceNamed_(AppKit.NSAppearanceNameDarkAqua))
    panel.setCollectionBehavior_(AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
                                 | AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary)
    root = flipped(0, 0, WIDTH, HEIGHT)
    root.setWantsLayer_(True)
    panel.setContentView_(root)

    # the drop: a plain layer in the capsule's colour; animating a layer is smooth, unlike resizing views
    blob = Quartz.CALayer.layer()
    blob.setBackgroundColor_(Quartz.CGColorCreateGenericRGB(*PILL_RGBA))
    blob.setShadowOpacity_(0.45)
    blob.setShadowRadius_(18)
    blob.setShadowOffset_((0, 8))
    blob.setBorderWidth_(0.5)
    blob.setBorderColor_(Quartz.CGColorCreateGenericRGB(1, 1, 1, 0.13))
    root.layer().addSublayer_(blob)

    content = flipped(0, 0, WIDTH, HEIGHT)      # the window's contents, placed over the blob's final shape
    content.setWantsLayer_(True)
    content.layer().setCornerRadius_(RADIUS)
    content.layer().setMasksToBounds_(True)
    root.addSubview_(content)
    content.addSubview_(logo_view())
    content.addSubview_(label("Dictate", 46, 16, 120, 18, 13.5, AppKit.NSFontWeightBold))
    note = label("", WIDTH - 150, 18, 100, 15, 11, AppKit.NSFontWeightMedium, 0.55, AppKit.NSTextAlignmentRight)
    content.addSubview_(note)
    closer = AppKit.NSButton.alloc().initWithFrame_(AppKit.NSMakeRect(WIDTH - 34, 15, 20, 20))
    closer.setBordered_(False)
    image = AppKit.NSImage.imageWithSystemSymbolName_accessibilityDescription_("xmark.circle.fill", t("Close"))
    closer.setImage_(image.imageWithSymbolConfiguration_(
        AppKit.NSImageSymbolConfiguration.configurationWithPointSize_weight_(15, AppKit.NSFontWeightRegular)))
    closer.setContentTintColor_(_white(0.3))
    closer.setToolTip_(t("Close"))
    bind(closer, lambda s: close())
    content.addSubview_(closer)
    tabs = AppKit.NSSegmentedControl.segmentedControlWithLabels_trackingMode_target_action_(
        [t(name) for name, _build in TABS], AppKit.NSSegmentSwitchTrackingSelectOne, None, None)
    tabs.setControlSize_(AppKit.NSControlSizeSmall)
    tabs.setSegmentDistribution_(AppKit.NSSegmentDistributionFillEqually)
    tabs.setFrame_(AppKit.NSMakeRect(12, 46, WIDTH - 24, 24))
    tabs.setSelectedSegment_(0)
    bind(tabs, lambda s: show_tab(s.selectedSegment()))
    content.addSubview_(tabs)
    scroll = AppKit.NSScrollView.alloc().initWithFrame_(AppKit.NSMakeRect(0, HEADER, WIDTH, HEIGHT - HEADER - FOOTER))
    scroll.setHasVerticalScroller_(True)
    scroll.setDrawsBackground_(False)
    scroll.setAutohidesScrollers_(True)
    scroll.setScrollerStyle_(AppKit.NSScrollerStyleOverlay)
    content.addSubview_(scroll)
    content.addSubview_(hairline(0, HEIGHT - FOOTER, WIDTH))
    content.addSubview_(label(t("{name} · idea lamas51", name=AUTHOR), 14, HEIGHT - FOOTER + 10, 190, 14, 10.5, alpha=0.38))
    github = AppKit.NSButton.alloc().initWithFrame_(AppKit.NSMakeRect(WIDTH - 82, HEIGHT - FOOTER + 6, 70, 22))
    github.setBordered_(False)
    github.setAttributedTitle_(AppKit.NSAttributedString.alloc().initWithString_attributes_(
        "GitHub ↗", {AppKit.NSForegroundColorAttributeName: AppKit.NSColor.systemBlueColor(),
                     AppKit.NSFontAttributeName: AppKit.NSFont.systemFontOfSize_weight_(11, AppKit.NSFontWeightSemibold)}))
    github.setAlignment_(AppKit.NSTextAlignmentRight)
    github.setToolTip_(GITHUB_URL)
    bind(github, open_github)
    content.addSubview_(github)
    _state.update(window=panel, root=root, blob=blob, content=content, scroll=scroll, tabs=tabs, note=note)
    return panel


def is_open():
    window = _state.get("window")
    return window is not None and window.isVisible() and not _state.get("busy")


def _keyframes(layer, key, values, times, duration, timing):
    import Quartz

    animation = Quartz.CAKeyframeAnimation.animationWithKeyPath_(key)
    animation.setValues_(values)
    animation.setKeyTimes_(times)
    animation.setDuration_(duration)
    animation.setTimingFunctions_([_timing(*timing)] * (len(values) - 1))
    layer.addAnimation_forKey_(animation, key)


def _ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def _ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _settle(x, omega=9.0):
    """A critically damped spring on 0..1: fast start, soft landing, never past the target
    (the Dynamic Island feel without the bounce). Normalised so it ends exactly at 1."""
    import math
    x = max(0.0, min(1.0, x))
    f = lambda v: 1 - (1 + omega * v) * math.exp(-omega * v)
    return f(x) / f(1.0)


def _morph_frames(pill, final, steps=40):
    """Like the Dynamic Island: the capsule grows in every direction at once from where it sits,
    staying fully rounded until it is big, then its corners settle to the window's radius."""
    frames = []
    p_bottom, f_bottom = pill.origin.y + pill.size.height, final.origin.y + final.size.height
    p_cx, f_cx = pill.origin.x + pill.size.width / 2, final.origin.x + final.size.width / 2
    for k in range(steps + 1):
        e = _settle(k / steps)
        w = pill.size.width + (final.size.width - pill.size.width) * e
        h = pill.size.height + (final.size.height - pill.size.height) * e
        bottom = p_bottom + (f_bottom - p_bottom) * e
        cx = p_cx + (f_cx - p_cx) * e
        r = min(min(w, h) / 2, pill.size.height / 2 + (RADIUS * 2.2 - pill.size.height / 2) * e)
        r = r + (RADIUS - r) * max(0.0, (e - 0.75) / 0.25)
        frames.append(((w, h), (cx, bottom - h / 2), r))
    return frames


def _drop(opening):
    """PowerPoint-style morph: the capsule itself becomes the window in one smooth motion (and back)."""
    import AppKit
    import Quartz

    blob, pill, final = _state["blob"], _state["pill_rect"], _state["final_rect"]
    shapes = _morph_frames(pill, final)
    if not opening:
        shapes.reverse()
    duration = 0.5 if opening else 0.34
    times = [k / (len(shapes) - 1) for k in range(len(shapes))]
    end = shapes[-1]
    Quartz.CATransaction.begin()
    Quartz.CATransaction.setDisableActions_(True)
    blob.setBounds_(((0, 0), end[0]))
    blob.setPosition_(end[1])
    blob.setCornerRadius_(end[2])
    blob.setOpacity_(1.0 if opening else 0.0)
    Quartz.CATransaction.commit()
    linear = (0.0, 0.0, 1.0, 1.0)    # the easing is in the frames themselves
    _keyframes(blob, "bounds", [AppKit.NSValue.valueWithRect_(((0, 0), sz)) for sz, _c, _r in shapes], times, duration, linear)
    _keyframes(blob, "position", [AppKit.NSValue.valueWithPoint_(c) for _s, c, _r in shapes], times, duration, linear)
    _keyframes(blob, "cornerRadius", [r for _s, _c, r in shapes], times, duration, linear)
    if not opening:   # at the end the shape is the capsule again; the real capsule takes over
        fade = Quartz.CABasicAnimation.animationWithKeyPath_("opacity")
        fade.setFromValue_(1.0)
        fade.setToValue_(0.0)
        fade.setBeginTime_(Quartz.CACurrentMediaTime() + duration - 0.03)
        fade.setDuration_(0.03)
        fade.setFillMode_(Quartz.kCAFillModeBackwards)
        blob.addAnimation_forKey_(fade, "opacity")
    layer = _state["content"].layer()
    animation = Quartz.CABasicAnimation.animationWithKeyPath_("opacity")
    animation.setFromValue_(0.0 if opening else 1.0)
    animation.setToValue_(1.0 if opening else 0.0)
    animation.setDuration_(0.22 if opening else 0.08)
    animation.setTimingFunction_(_timing(0.4, 0.0, 0.2, 1.0))
    if opening:
        animation.setBeginTime_(Quartz.CACurrentMediaTime() + duration * 0.62)
        animation.setFillMode_(Quartz.kCAFillModeBackwards)
    layer.addAnimation_forKey_(animation, "opacity")
    layer.setOpacity_(1.0 if opening else 0.0)
    capsule = _state.get("capsule_window")
    if capsule is not None:      # the capsule becomes the window, so it is not shown twice
        if opening:
            capsule.setAlphaValue_(0.0)
        else:
            _after(duration, lambda: capsule.setAlphaValue_(_state.get("capsule_alpha", 0.7)))


def close():
    import AppKit

    window = _state.get("window")
    monitor = _state.pop("monitor", None)
    if monitor is not None:
        AppKit.NSEvent.removeMonitor_(monitor)
    if window is None or not window.isVisible() or _state.get("busy"):
        return
    _state["busy"] = True
    _drop(False)

    def done():
        window.orderOut_(None)
        _state["busy"] = False

    _after(0.36, done)


def toggle(dm, controller, anchor_view):
    """Right click: the window is born out of the capsule. Again (or a click elsewhere): it pours back."""
    import AppKit

    if _state.get("busy"):
        return
    if is_open():
        close()
        return
    window = _state.get("window") or build(dm, controller)
    _state.update(dm=dm, controller=controller)
    show_tab(_state.get("tab", 0))
    _state["tabs"].setSelectedSegment_(_state.get("tab", 0))
    pill = anchor_view.window().frame() if anchor_view is not None and anchor_view.window() is not None else None
    if pill is not None:
        _state["capsule_window"] = anchor_view.window()
        _state["capsule_alpha"] = anchor_view.window().alphaValue()
    screen = (anchor_view.window().screen() if pill is not None else AppKit.NSScreen.mainScreen()).visibleFrame()
    if pill is None:
        pill = AppKit.NSMakeRect(screen.origin.x + screen.size.width / 2 - 20, screen.origin.y + 100, 40, 30)
    x = pill.origin.x + pill.size.width / 2 - WIDTH / 2
    y = pill.origin.y + pill.size.height + GAP
    x = min(max(x, screen.origin.x + 8), screen.origin.x + screen.size.width - WIDTH - 8)
    y = min(y, screen.origin.y + screen.size.height - HEIGHT - 8)
    # one transparent window over the capsule and the window shape; empty parts let clicks through
    left, bottom = min(x, pill.origin.x) - PAD, pill.origin.y - PAD
    right, top = max(x + WIDTH, pill.origin.x + pill.size.width) + PAD, y + HEIGHT + PAD
    window.setFrame_display_(AppKit.NSMakeRect(left, bottom, right - left, top - bottom), False)
    _state["root"].setFrame_(AppKit.NSMakeRect(0, 0, right - left, top - bottom))

    def flip(r_x, r_y, w, h):   # screen coordinates → the flipped root view
        return AppKit.NSMakeRect(r_x - left, top - (r_y + h), w, h)

    _state["pill_rect"] = flip(pill.origin.x, pill.origin.y, pill.size.width, pill.size.height)
    _state["final_rect"] = final = flip(x, y, WIDTH, HEIGHT)
    _state["content"].setFrame_(final)
    _state["busy"] = True
    window.orderFrontRegardless()
    window.makeKeyWindow()
    _drop(True)
    _after(0.5, lambda: _state.__setitem__("busy", False))
    mask = (AppKit.NSEventMaskLeftMouseDown | AppKit.NSEventMaskRightMouseDown | AppKit.NSEventMaskOtherMouseDown)
    _state["monitor"] = AppKit.NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(mask, lambda event: close())
