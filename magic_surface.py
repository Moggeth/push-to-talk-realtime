"""Transient non-activating Windows surface for the verified insertion rectangles."""

import ctypes as c
from contextlib import ExitStack
from ctypes import wintypes as w

from PIL import Image

from cursor_indicator import premultiplied_bgra_bytes


def bind(lib, name, result, *args):
    func = getattr(lib, name)
    func.argtypes = args
    func.restype = result
    return func


user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
ptr = c.c_void_p
num = c.c_int
get_dc = bind(user, "GetDC", ptr, ptr)
release = bind(user, "ReleaseDC", num, ptr, ptr)
create_dc = bind(gdi, "CreateCompatibleDC", ptr, ptr)
delete_dc = bind(gdi, "DeleteDC", num, ptr)
dib = bind(gdi, "CreateDIBSection", ptr, ptr, ptr, num, ptr, ptr, num)
select = bind(gdi, "SelectObject", ptr, ptr, ptr)
delete = bind(gdi, "DeleteObject", num, ptr)
copy = bind(gdi, "BitBlt", num, ptr, num, num, num, num, ptr, num, num, w.DWORD)
create = bind(
    user,
    "CreateWindowExW",
    ptr,
    w.DWORD,
    w.LPCWSTR,
    w.LPCWSTR,
    w.DWORD,
    num,
    num,
    num,
    num,
    ptr,
    ptr,
    ptr,
    ptr,
)
destroy = bind(user, "DestroyWindow", num, ptr)
update = bind(user, "UpdateLayeredWindow", num, ptr, ptr, ptr, ptr, ptr, ptr, w.DWORD, ptr, w.DWORD)
show_window = bind(user, "ShowWindow", num, ptr, num)
foreground = bind(user, "GetForegroundWindow", ptr)
input_info = bind(user, "GetLastInputInfo", num, ptr)
set_dpi = bind(user, "SetThreadDpiAwarenessContext", ptr, ptr)


def checked(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def still_focused(hwnd):
    return hwnd and foreground() == hwnd


def last_input():
    info = (w.DWORD * 2)(8, 0)
    checked(input_info(info))
    return info[1]


class Surface(ExitStack):
    def __init__(self, x, y, size):
        super().__init__()
        self.origin = w.POINT(x, y)
        self.size = w.SIZE(*size)
        self.dimensions = size

    def __enter__(self):
        try:
            self._open()
            return self
        except BaseException:
            self.close()
            raise

    def _open(self):
        previous = checked(set_dpi(-4))  # Per-monitor V2, UIA reports physical pixels.
        self.callback(set_dpi, previous)
        width, height = self.dimensions
        self.screen = checked(get_dc(None))
        self.callback(release, None, self.screen)
        self.dc = checked(create_dc(self.screen))
        self.callback(delete_dc, self.dc)
        # BITMAPINFOHEADER, top-down 32-bit BGRA.
        header = (c.c_int32 * 10)(40, width, -height, (32 << 16) | 1)
        self.bits = ptr()
        bitmap = checked(dib(self.dc, header, 0, c.byref(self.bits), None, 0))
        self.callback(delete, bitmap)
        old = checked(select(self.dc, bitmap))
        self.callback(select, self.dc, old)
        # WS_EX_LAYERED | TRANSPARENT | NOACTIVATE | TOOLWINDOW | TOPMOST
        self.hwnd = checked(
            create(
                0x080800A8, "STATIC", "", 0x80000000, 0, 0, width, height, None, None, None, None
            )
        )
        self.callback(destroy, self.hwnd)
        self.shown = False

    def read(self, rect):
        x, y, right, bottom = rect
        width, height = right - x, bottom - y
        checked(copy(self.dc, 0, 0, width, height, self.screen, x, y, 0x00CC0020))
        checked(gdi.GdiFlush())
        stride = self.dimensions[0] * 4
        pixels = c.string_at(self.bits, stride * height)
        return Image.frombytes("RGB", (width, height), pixels, "raw", "BGRX", stride)

    def show(self, image):
        data = premultiplied_bgra_bytes(image)
        c.memmove(self.bits, data, len(data))
        blend = (c.c_ubyte * 4)(0, 0, 255, 1)
        checked(
            update(
                self.hwnd,
                None,
                c.byref(self.origin),
                c.byref(self.size),
                self.dc,
                c.byref(w.POINT()),
                0,
                blend,
                2,
            )
        )
        if not self.shown:
            show_window(self.hwnd, 4)  # SW_SHOWNOACTIVATE
            self.shown = True
