# dmgbuild settings; defines are passed with -D (app=<path to Dictate.app>, background=<tiff>, icon=<icns>)
import os

app = defines["app"]            # noqa: F821
background = defines["background"]   # noqa: F821
icon = defines["icon"]          # noqa: F821

format = "UDZO"
size = None
files = [app]
symlinks = {"Applications": "/Applications"}
badge_icon = icon
icon_locations = {os.path.basename(app): (170, 190), "Applications": (490, 190)}
background = background
window_rect = ((200, 120), (660, 400))
default_view = "icon-view"
show_icon_preview = False
show_status_bar = False
show_tab_view = False
show_toolbar = False
show_pathbar = False
show_sidebar = False
icon_size = 128
text_size = 13
arrange_by = None
