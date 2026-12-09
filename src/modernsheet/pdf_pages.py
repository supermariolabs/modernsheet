"""The pages of a PDF file as pictures (SPEC §2.2c: a draft in a PDF), behind one interface for every platform.

A renderer says how many pages a PDF has and how large they are (`sizes`), and draws one of them as a picture,
JPEG or PNG (`render`; Flet, reportlab and SVG take both). Each platform has its own, with the PDF reader of the
system, so any PDF is drawn as the system's own viewer draws it, and no PDF library of ours:

- macOS, iPadOS, iOS: Quartz (CoreGraphics + ImageIO, what PDFKit draws with), through ctypes: `QuartzRenderer`;
- Windows 10 and later: Windows.Data.Pdf (WinRT), through ctypes and shcore.dll: `WindowsRenderer`;
- Linux: Poppler (poppler-glib + cairo, the library of the GNOME and KDE viewers), through ctypes: `PopplerRenderer`;
- Android: android.graphics.pdf.PdfRenderer, through pyjnius (the bridge to Java, built for Android by Flet):
  `AndroidRenderer`.

Where a renderer cannot be loaded (Linux without Poppler, an old system) `renderer()` is None and the layout shows a
page saying so. Pillow (needed by reportlab anyway) turns raw pixels into JPEG. The pictures are kept in a small cache
(the preview redraws often).
"""
from __future__ import annotations

import ctypes as c
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Protocol


class PdfRenderer(Protocol):
    name: str

    def sizes(self, path: str) -> list[tuple[float, float]]:
        """Width and height of every page, in points, as shown (its rotation applied). Raises OSError if unreadable."""

    def render(self, path: str, index: int, scale: float) -> bytes:
        """Page `index` (from 0) as a JPEG or PNG picture, `scale` pixels per point, on white."""


# ---- Apple: Quartz -----------------------------------------------------------------------------------------------

class _Rect(c.Structure):
    _fields_ = [("x", c.c_double), ("y", c.c_double), ("w", c.c_double), ("h", c.c_double)]


class _Affine(c.Structure):
    _fields_ = [("a", c.c_double), ("b", c.c_double), ("c", c.c_double), ("d", c.c_double),
                ("tx", c.c_double), ("ty", c.c_double)]


class QuartzRenderer:
    """CoreGraphics' PDF reader (CGPDFDocument), drawn into a bitmap and written as JPEG by ImageIO."""

    name = "quartz"
    FRAMEWORKS = "/System/Library/Frameworks/{0}.framework/{0}"
    MEDIA_BOX = 0                     # kCGPDFMediaBox
    UTF8 = 0x08000100                 # kCFStringEncodingUTF8
    PREMULTIPLIED_LAST = 1            # kCGImageAlphaPremultipliedLast

    def __init__(self):
        load = lambda name: c.cdll.LoadLibrary(self.FRAMEWORKS.format(name))
        self.cf, self.cg, self.io = cf, cg, io = load("CoreFoundation"), load("CoreGraphics"), load("ImageIO")
        P, S, D, I, B = c.c_void_p, c.c_size_t, c.c_double, c.c_int, c.c_bool
        sig = {
            (cf, "CFURLCreateFromFileSystemRepresentation"): (P, [P, c.c_char_p, c.c_long, B]),
            (cf, "CFStringCreateWithCString"): (P, [P, c.c_char_p, c.c_uint32]),
            (cf, "CFDataCreateMutable"): (P, [P, c.c_long]),
            (cf, "CFDataGetLength"): (c.c_long, [P]),
            (cf, "CFDataGetBytePtr"): (P, [P]),
            (cf, "CFDictionaryCreate"): (P, [P, P, P, c.c_long, P, P]),
            (cf, "CFNumberCreate"): (P, [P, I, P]),
            (cf, "CFRelease"): (None, [P]),
            (cg, "CGPDFDocumentCreateWithURL"): (P, [P]),
            (cg, "CGPDFDocumentGetNumberOfPages"): (S, [P]),
            (cg, "CGPDFDocumentGetPage"): (P, [P, S]),
            (cg, "CGPDFDocumentRelease"): (None, [P]),
            (cg, "CGPDFPageGetBoxRect"): (_Rect, [P, I]),
            (cg, "CGPDFPageGetRotationAngle"): (I, [P]),
            (cg, "CGPDFPageGetDrawingTransform"): (_Affine, [P, I, _Rect, I, B]),
            (cg, "CGColorSpaceCreateDeviceRGB"): (P, []),
            (cg, "CGColorSpaceRelease"): (None, [P]),
            (cg, "CGBitmapContextCreate"): (P, [P, S, S, S, S, P, c.c_uint32]),
            (cg, "CGBitmapContextCreateImage"): (P, [P]),
            (cg, "CGContextRelease"): (None, [P]),
            (cg, "CGContextSetRGBFillColor"): (None, [P, D, D, D, D]),
            (cg, "CGContextFillRect"): (None, [P, _Rect]),
            (cg, "CGContextScaleCTM"): (None, [P, D, D]),
            (cg, "CGContextConcatCTM"): (None, [P, _Affine]),
            (cg, "CGContextDrawPDFPage"): (None, [P, P]),
            (cg, "CGImageRelease"): (None, [P]),
            (io, "CGImageDestinationCreateWithData"): (P, [P, P, S, P]),
            (io, "CGImageDestinationAddImage"): (None, [P, P, P]),
            (io, "CGImageDestinationFinalize"): (B, [P]),
        }
        for (lib, fn), (res, args) in sig.items():
            f = getattr(lib, fn)
            f.restype, f.argtypes = res, args
        self.jpeg = cf.CFStringCreateWithCString(None, b"public.jpeg", self.UTF8)
        self.quality_key = c.c_void_p.in_dll(io, "kCGImageDestinationLossyCompressionQuality")

    def _open(self, path: str):
        raw = os.fsencode(path)
        url = self.cf.CFURLCreateFromFileSystemRepresentation(None, raw, len(raw), False)
        doc = self.cg.CGPDFDocumentCreateWithURL(url) if url else None
        if url:
            self.cf.CFRelease(url)
        if not doc:
            raise OSError(f"{path}: not a readable PDF")
        return doc

    def _size(self, page) -> tuple[float, float]:
        r = self.cg.CGPDFPageGetBoxRect(page, self.MEDIA_BOX)
        turned = self.cg.CGPDFPageGetRotationAngle(page) % 180 == 90
        return (r.h, r.w) if turned else (r.w, r.h)

    def sizes(self, path: str) -> list[tuple[float, float]]:
        doc = self._open(path)
        try:
            return [self._size(self.cg.CGPDFDocumentGetPage(doc, i + 1))
                    for i in range(self.cg.CGPDFDocumentGetNumberOfPages(doc))]
        finally:
            self.cg.CGPDFDocumentRelease(doc)

    def render(self, path: str, index: int, scale: float) -> bytes:
        cg, cf, io = self.cg, self.cf, self.io
        doc = self._open(path)
        ctx = space = image = data = dest = opts = number = None
        try:
            if not 0 <= index < cg.CGPDFDocumentGetNumberOfPages(doc):
                raise OSError(f"{path}: no page {index + 1}")
            page = cg.CGPDFDocumentGetPage(doc, index + 1)
            w, h = self._size(page)
            pw, ph = max(int(w * scale), 1), max(int(h * scale), 1)
            space = cg.CGColorSpaceCreateDeviceRGB()
            ctx = cg.CGBitmapContextCreate(None, pw, ph, 8, 0, space, self.PREMULTIPLIED_LAST)
            if not ctx:
                raise OSError("no memory for the page")
            cg.CGContextSetRGBFillColor(ctx, 1.0, 1.0, 1.0, 1.0)
            cg.CGContextFillRect(ctx, _Rect(0, 0, pw, ph))
            cg.CGContextScaleCTM(ctx, pw / w, ph / h)
            # the page's own transform: its box onto (0, 0, w, h), turned as it asks
            cg.CGContextConcatCTM(ctx, cg.CGPDFPageGetDrawingTransform(page, self.MEDIA_BOX, _Rect(0, 0, w, h), 0, True))
            cg.CGContextDrawPDFPage(ctx, page)
            image = cg.CGBitmapContextCreateImage(ctx)
            data = cf.CFDataCreateMutable(None, 0)
            dest = io.CGImageDestinationCreateWithData(data, self.jpeg, 1, None)
            quality = c.c_double(0.9)
            number = cf.CFNumberCreate(None, 13, c.byref(quality))          # kCFNumberDoubleType
            keys, values = (c.c_void_p * 1)(self.quality_key), (c.c_void_p * 1)(number)
            opts = cf.CFDictionaryCreate(None, keys, values, 1, None, None)
            io.CGImageDestinationAddImage(dest, image, opts)
            if not io.CGImageDestinationFinalize(dest):
                raise OSError("the page could not be written")
            return c.string_at(cf.CFDataGetBytePtr(data), cf.CFDataGetLength(data))
        finally:
            for obj, free in ((opts, cf.CFRelease), (number, cf.CFRelease), (dest, cf.CFRelease), (data, cf.CFRelease),
                              (image, cg.CGImageRelease), (ctx, cg.CGContextRelease), (space, cg.CGColorSpaceRelease)):
                if obj:
                    free(obj)
            cg.CGPDFDocumentRelease(doc)


def _jpeg(mode: str, size: tuple[int, int], data: bytes, raw: str, stride: int) -> bytes:
    """Raw pixels as a JPEG picture (Pillow)."""
    import io
    from PIL import Image
    out = io.BytesIO()
    Image.frombuffer("RGB", size, data, "raw", raw, stride, 1).save(out, "JPEG", quality=90)
    return out.getvalue()


# ---- Linux: Poppler ----------------------------------------------------------------------------------------------

class PopplerRenderer:
    """poppler-glib draws the page with cairo into an image in memory."""

    name = "poppler"
    LIBS = {"poppler": ("libpoppler-glib.so.8", "libpoppler-glib.so", "libpoppler-glib.8.dylib"),
            "cairo": ("libcairo.so.2", "libcairo.so", "libcairo.2.dylib"),
            "gobject": ("libgobject-2.0.so.0", "libgobject-2.0.so", "libgobject-2.0.0.dylib"),
            "glib": ("libglib-2.0.so.0", "libglib-2.0.so", "libglib-2.0.0.dylib")}
    RGB24 = 1                         # CAIRO_FORMAT_RGB24: 32 bits a pixel, B G R x in memory (little endian)

    def __init__(self):
        def load(names):
            for n in names:
                try:
                    return c.CDLL(n)
                except OSError:
                    continue
            raise OSError(f"{names[0]} not found")
        pop, cairo, gobj, glib = (load(self.LIBS[k]) for k in ("poppler", "cairo", "gobject", "glib"))
        self.pop, self.cairo, self.gobj, self.glib = pop, cairo, gobj, glib
        P, D, I = c.c_void_p, c.c_double, c.c_int
        sig = {
            (glib, "g_filename_to_uri"): (P, [c.c_char_p, c.c_char_p, P]),
            (glib, "g_free"): (None, [P]),
            (glib, "g_error_free"): (None, [P]),
            (gobj, "g_object_unref"): (None, [P]),
            (pop, "poppler_document_new_from_file"): (P, [P, c.c_char_p, c.POINTER(c.c_void_p)]),
            (pop, "poppler_document_get_n_pages"): (I, [P]),
            (pop, "poppler_document_get_page"): (P, [P, I]),
            (pop, "poppler_page_get_size"): (None, [P, c.POINTER(D), c.POINTER(D)]),
            (pop, "poppler_page_render"): (None, [P, P]),
            (cairo, "cairo_image_surface_create"): (P, [I, I, I]),
            (cairo, "cairo_image_surface_get_data"): (P, [P]),
            (cairo, "cairo_image_surface_get_stride"): (I, [P]),
            (cairo, "cairo_surface_flush"): (None, [P]),
            (cairo, "cairo_surface_destroy"): (None, [P]),
            (cairo, "cairo_create"): (P, [P]),
            (cairo, "cairo_destroy"): (None, [P]),
            (cairo, "cairo_set_source_rgb"): (None, [P, D, D, D]),
            (cairo, "cairo_paint"): (None, [P]),
            (cairo, "cairo_scale"): (None, [P, D, D]),
        }
        for (lib, fn), (res, args) in sig.items():
            f = getattr(lib, fn)
            f.restype, f.argtypes = res, args

    def _open(self, path: str):
        err = c.c_void_p()
        uri = self.glib.g_filename_to_uri(os.fsencode(os.path.abspath(path)), None, None)
        if not uri:
            raise OSError(f"{path}: bad file name")
        try:
            doc = self.pop.poppler_document_new_from_file(uri, None, c.byref(err))
        finally:
            self.glib.g_free(uri)
        if err.value:
            self.glib.g_error_free(err)
        if not doc:
            raise OSError(f"{path}: not a readable PDF")
        return doc

    def _size(self, page) -> tuple[float, float]:
        w, h = c.c_double(), c.c_double()
        self.pop.poppler_page_get_size(page, c.byref(w), c.byref(h))
        return w.value, h.value

    def sizes(self, path: str) -> list[tuple[float, float]]:
        doc = self._open(path)
        try:
            out = []
            for i in range(self.pop.poppler_document_get_n_pages(doc)):
                page = self.pop.poppler_document_get_page(doc, i)
                out.append(self._size(page))
                self.gobj.g_object_unref(page)
            return out
        finally:
            self.gobj.g_object_unref(doc)

    def render(self, path: str, index: int, scale: float) -> bytes:
        cairo = self.cairo
        doc = self._open(path)
        page = surface = cr = None
        try:
            if not 0 <= index < self.pop.poppler_document_get_n_pages(doc):
                raise OSError(f"{path}: no page {index + 1}")
            page = self.pop.poppler_document_get_page(doc, index)
            w, h = self._size(page)
            pw, ph = max(int(w * scale), 1), max(int(h * scale), 1)
            surface = cairo.cairo_image_surface_create(self.RGB24, pw, ph)
            cr = cairo.cairo_create(surface)
            cairo.cairo_set_source_rgb(cr, 1.0, 1.0, 1.0)
            cairo.cairo_paint(cr)
            cairo.cairo_scale(cr, pw / w, ph / h)
            self.pop.poppler_page_render(page, cr)
            cairo.cairo_surface_flush(surface)
            stride = cairo.cairo_image_surface_get_stride(surface)
            data = c.string_at(cairo.cairo_image_surface_get_data(surface), stride * ph)
            return _jpeg("RGB", (pw, ph), data, "BGRX", stride)
        finally:
            if cr:
                cairo.cairo_destroy(cr)
            if surface:
                cairo.cairo_surface_destroy(surface)
            if page:
                self.gobj.g_object_unref(page)
            self.gobj.g_object_unref(doc)


# ---- Windows: Windows.Data.Pdf -----------------------------------------------------------------------------------

_HRESULT = getattr(c, "HRESULT", c.c_long)     # Windows only: a failing HRESULT raises OSError


class _Guid(c.Structure):
    _fields_ = [("bytes", c.c_ubyte * 16)]

    @classmethod
    def of(cls, text: str) -> "_Guid":
        import uuid
        return cls.from_buffer_copy(uuid.UUID(text).bytes_le)


class _Size(c.Structure):
    _fields_ = [("w", c.c_float), ("h", c.c_float)]


class WindowsRenderer:
    """WinRT's PdfDocument: the file opened as a stream (shcore's CreateRandomAccessStreamOnFile), the page rendered
    into a stream in memory as PNG, read back through a COM IStream (CreateStreamOverRandomAccessStream). Every
    asynchronous call is waited for by polling its IAsyncInfo. Interfaces called by their vtable slots (IInspectable
    has 6 methods: IUnknown's 3, GetIids, GetRuntimeClassName, GetTrustLevel)."""

    name = "windows"
    IID_RANDOM_ACCESS_STREAM = "905a0fe1-bc53-11df-8c49-001e4fc686da"
    IID_PDF_DOCUMENT_STATICS = "433a0b5f-c007-4788-90f2-08143d922599"
    IID_PDF_DOCUMENT = "ac7ebedd-80fa-4089-846e-81b77ff5a86c"
    IID_PDF_PAGE = "9db4b0c8-5320-4cfc-ad76-493fdad0e594"
    IID_PDF_RENDER_OPTIONS = "3c98056f-b7cf-4c29-9a04-52d90267f425"
    IID_ASYNC_INFO = "00000036-0000-0000-c000-000000000046"
    IID_STREAM = "0000000c-0000-0000-c000-000000000046"
    DIP = 72 / 96                     # WinRT sizes are in device independent pixels (1/96 inch)

    def __init__(self):
        if sys.platform != "win32":
            raise OSError("Windows only")
        self.combase, self.shcore = c.WinDLL("combase"), c.WinDLL("shcore")
        cb, sh = self.combase, self.shcore
        H, P = _HRESULT, c.c_void_p
        for lib, fn, args in ((cb, "RoInitialize", [c.c_int]),
                              (cb, "WindowsCreateString", [c.c_wchar_p, c.c_uint32, c.POINTER(P)]),
                              (cb, "RoGetActivationFactory", [P, c.POINTER(_Guid), c.POINTER(P)]),
                              (cb, "RoActivateInstance", [P, c.POINTER(P)]),
                              (sh, "CreateRandomAccessStreamOnFile", [c.c_wchar_p, c.c_uint32, c.POINTER(_Guid), c.POINTER(P)]),
                              (sh, "CreateStreamOverRandomAccessStream", [P, c.POINTER(_Guid), c.POINTER(P)])):
            f = getattr(lib, fn)
            f.restype, f.argtypes = (c.c_long if fn == "RoInitialize" else H), args
        cb.WindowsDeleteString.restype, cb.WindowsDeleteString.argtypes = H, [P]
        cb.RoInitialize(1)                # multithreaded; already initialized (any way) is fine
        self.pdf_statics = self._factory("Windows.Data.Pdf.PdfDocument", self.IID_PDF_DOCUMENT_STATICS)

    # -- COM by hand
    def _hstring(self, text: str):
        h = c.c_void_p()
        self.combase.WindowsCreateString(text, len(text), c.byref(h))
        return h

    def _factory(self, cls: str, iid: str):
        name, out = self._hstring(cls), c.c_void_p()
        try:
            self.combase.RoGetActivationFactory(name, c.byref(_Guid.of(iid)), c.byref(out))
        finally:
            self.combase.WindowsDeleteString(name)
        return out

    def _new(self, cls: str, iid: str):
        name, obj = self._hstring(cls), c.c_void_p()
        try:
            self.combase.RoActivateInstance(name, c.byref(obj))
        finally:
            self.combase.WindowsDeleteString(name)
        try:
            return self._qi(obj, iid)
        finally:
            self._release(obj)

    @staticmethod
    def _method(obj, slot: int, *argtypes, restype=_HRESULT):
        vtable = c.cast(obj, c.POINTER(c.POINTER(c.c_void_p))).contents
        return c.WINFUNCTYPE(restype, c.c_void_p, *argtypes)(vtable[slot])

    def _call(self, obj, slot: int, *args):
        """A method returning HRESULT; args as (ctype, value) pairs."""
        return self._method(obj, slot, *(t for t, _ in args))(obj, *(v for _, v in args))

    def _out(self, obj, slot: int, *args):
        """A method whose last parameter is an interface pointer it returns."""
        out = c.c_void_p()
        self._call(obj, slot, *args, (c.POINTER(c.c_void_p), c.byref(out)))
        return out

    def _qi(self, obj, iid: str):
        out = c.c_void_p()
        self._method(obj, 0, c.POINTER(_Guid), c.POINTER(c.c_void_p))(obj, c.byref(_Guid.of(iid)), c.byref(out))
        return out

    def _release(self, obj) -> None:
        if obj and obj.value:
            self._method(obj, 2, restype=c.c_ulong)(obj)

    def _wait(self, op) -> None:
        """Until the asynchronous operation is over; an error if it failed (IAsyncInfo: Status 7, ErrorCode 8)."""
        import time
        info = self._qi(op, self.IID_ASYNC_INFO)
        try:
            status = c.c_int(0)
            deadline = time.monotonic() + 30
            while True:
                self._call(info, 7, (c.POINTER(c.c_int), c.byref(status)))
                if status.value != 0 or time.monotonic() > deadline:      # 0 Started, 1 Completed
                    break
                time.sleep(0.003)
            if status.value != 1:
                raise OSError(f"PDF: asynchronous call ended with status {status.value}")
        finally:
            self._release(info)

    def _result(self, op):
        """Wait for an IAsyncOperation<T> and take its result (GetResults: slot 8)."""
        try:
            self._wait(op)
            return self._out(op, 8)
        finally:
            self._release(op)

    # -- the document
    def _open(self, path: str):
        stream = c.c_void_p()
        self.shcore.CreateRandomAccessStreamOnFile(os.path.abspath(path), 0, c.byref(_Guid.of(self.IID_RANDOM_ACCESS_STREAM)),
                                                   c.byref(stream))
        try:            # IPdfDocumentStatics: LoadFromFileAsync 6, …WithPassword 7, LoadFromStreamAsync 8
            return self._result(self._out(self.pdf_statics, 8, (c.c_void_p, stream)))
        finally:
            self._release(stream)

    def _page(self, doc, index: int):
        return self._out(doc, 6, (c.c_uint32, index))           # IPdfDocument.GetPage

    def _count(self, doc) -> int:
        n = c.c_uint32()
        self._call(doc, 7, (c.POINTER(c.c_uint32), c.byref(n)))  # IPdfDocument.PageCount
        return n.value

    def _size(self, page) -> tuple[float, float]:
        s = _Size()
        self._call(page, 10, (c.POINTER(_Size), c.byref(s)))      # IPdfPage.Size (rotation applied)
        return s.w * self.DIP, s.h * self.DIP

    def sizes(self, path: str) -> list[tuple[float, float]]:
        doc = self._open(path)
        try:
            out = []
            for i in range(self._count(doc)):
                page = self._page(doc, i)
                out.append(self._size(page))
                self._release(page)
            return out
        finally:
            self._release(doc)

    def render(self, path: str, index: int, scale: float) -> bytes:
        doc = self._open(path)
        page = opts = memory = com = None
        try:
            if not 0 <= index < self._count(doc):
                raise OSError(f"{path}: no page {index + 1}")
            page = self._page(doc, index)
            w, h = self._size(page)
            opts = self._new("Windows.Data.Pdf.PdfPageRenderOptions", self.IID_PDF_RENDER_OPTIONS)
            self._call(opts, 9, (c.c_uint32, max(int(w * scale), 1)))      # SetDestinationWidth
            self._call(opts, 11, (c.c_uint32, max(int(h * scale), 1)))     # SetDestinationHeight
            memory = self._new("Windows.Storage.Streams.InMemoryRandomAccessStream", self.IID_RANDOM_ACCESS_STREAM)
            action = self._out(page, 7, (c.c_void_p, memory), (c.c_void_p, opts))   # RenderWithOptionsToStreamAsync
            try:
                self._wait(action)
            finally:
                self._release(action)
            com = c.c_void_p()
            self.shcore.CreateStreamOverRandomAccessStream(memory, c.byref(_Guid.of(self.IID_STREAM)), c.byref(com))
            # IStream: Read 3, Seek 5 (from the start: 0)
            self._call(com, 5, (c.c_longlong, 0), (c.c_uint32, 0), (c.c_void_p, None))
            chunks, buf, got = [], (c.c_ubyte * 65536)(), c.c_ulong()
            while True:
                self._method(com, 3, c.c_void_p, c.c_ulong, c.POINTER(c.c_ulong), restype=c.c_long)(
                    com, c.cast(buf, c.c_void_p), len(buf), c.byref(got))
                if not got.value:
                    break
                chunks.append(bytes(buf[:got.value]))
            return b"".join(chunks)                                          # PNG (the default encoder)
        finally:
            for obj in (com, memory, opts, page, doc):
                self._release(obj)


# ---- Android: PdfRenderer ----------------------------------------------------------------------------------------

class AndroidRenderer:
    """Android's own PdfRenderer (API 21+), through pyjnius; the bitmap compressed to JPEG by Android."""

    name = "android"

    def __init__(self):
        from jnius import autoclass                          # pyjnius: built for Android on pypi.flet.dev
        self.File = autoclass("java.io.File")
        self.Descriptor = autoclass("android.os.ParcelFileDescriptor")
        self.Renderer = autoclass("android.graphics.pdf.PdfRenderer")
        self.Page = autoclass("android.graphics.pdf.PdfRenderer$Page")
        self.Bitmap = autoclass("android.graphics.Bitmap")
        self.Config = autoclass("android.graphics.Bitmap$Config")
        self.Format = autoclass("android.graphics.Bitmap$CompressFormat")
        self.Bytes = autoclass("java.io.ByteArrayOutputStream")
        self.Color = autoclass("android.graphics.Color")

    def _open(self, path: str):
        try:
            fd = self.Descriptor.open(self.File(os.path.abspath(path)), self.Descriptor.MODE_READ_ONLY)
            return fd, self.Renderer(fd)
        except Exception as err:                                    # noqa: BLE001  Java exceptions
            raise OSError(f"{path}: {err}") from None

    def sizes(self, path: str) -> list[tuple[float, float]]:
        fd, pdf = self._open(path)
        try:
            out = []
            for i in range(pdf.getPageCount()):
                page = pdf.openPage(i)                              # one page open at a time
                out.append((float(page.getWidth()), float(page.getHeight())))   # points
                page.close()
            return out
        finally:
            pdf.close()
            fd.close()

    def render(self, path: str, index: int, scale: float) -> bytes:
        fd, pdf = self._open(path)
        try:
            if not 0 <= index < pdf.getPageCount():
                raise OSError(f"{path}: no page {index + 1}")
            page = pdf.openPage(index)
            try:
                pw, ph = max(int(page.getWidth() * scale), 1), max(int(page.getHeight() * scale), 1)
                bitmap = self.Bitmap.createBitmap(pw, ph, self.Config.ARGB_8888)
                bitmap.eraseColor(self.Color.WHITE)
                page.render(bitmap, None, None, self.Page.RENDER_MODE_FOR_DISPLAY)   # scaled to the bitmap
            finally:
                page.close()
            out = self.Bytes()
            bitmap.compress(self.Format.JPEG, 90, out)
            bitmap.recycle()
            data = out.toByteArray()
            return data if isinstance(data, bytes) else bytes(b & 0xFF for b in data)
        except OSError:
            raise
        except Exception as err:                                    # noqa: BLE001  Java exceptions
            raise OSError(f"{path}: {err}") from None
        finally:
            pdf.close()
            fd.close()


# ---- the platform's renderer -------------------------------------------------------------------------------------

def _android() -> bool:
    return sys.platform == "android" or "ANDROID_ROOT" in os.environ or hasattr(sys, "getandroidapilevel")


_RENDERER: list = []


def renderer_class(platform: str, android: bool = False):
    """The renderer of a platform (sys.platform), None if it has none."""
    if android:
        return AndroidRenderer
    if platform in ("darwin", "ios"):
        return QuartzRenderer
    if platform == "win32":
        return WindowsRenderer
    if platform.startswith("linux") or "bsd" in platform:
        return PopplerRenderer
    return None


def renderer() -> PdfRenderer | None:
    """This platform's renderer, or None where there is none yet (or its libraries cannot be loaded)."""
    if not _RENDERER:
        found = None
        kind = None if os.environ.get("MODERNSHEET_NO_PDF_RENDER") else renderer_class(sys.platform, _android())
        if kind is not None:
            try:
                found = kind()
            except Exception:                                     # noqa: BLE001  libraries missing or too old
                found = None
        _RENDERER.append(found)
    return _RENDERER[0]


def _stamp(path: str) -> tuple:
    st = os.stat(path)
    return (st.st_mtime_ns, st.st_size)


@lru_cache(maxsize=16)
def _sizes(path: str, stamp: tuple) -> tuple:
    return tuple(renderer().sizes(path))


@lru_cache(maxsize=48)
def _render(path: str, stamp: tuple, index: int, scale: float) -> bytes:
    return renderer().render(path, index, scale)


def sizes(path: str | Path) -> list[tuple[float, float]] | None:
    """The pages' sizes in points; None where PDFs cannot be drawn here. Raises OSError for a file that cannot be
    read."""
    if renderer() is None:
        return None
    return list(_sizes(str(path), _stamp(str(path))))


def render(path: str | Path, index: int, scale: float) -> bytes | None:
    """Page `index` as a JPEG or PNG picture, `scale` pixels per point (rounded, so that the cache serves a redraw); None if it cannot
    be drawn here or the file is gone."""
    if renderer() is None:
        return None
    try:
        return _render(str(path), _stamp(str(path)), index, round(max(scale, 0.25), 1))
    except Exception:                                             # noqa: BLE001  a failure is a page left empty
        return None


def mime(picture: bytes) -> str:
    """The picture's type, from its first bytes."""
    return "image/png" if picture[:4] == b"\x89PNG" else "image/jpeg"
