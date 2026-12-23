#!/usr/bin/env python3
"""Build FIlide Cursor multi-platform packages from svg/ + manifest.json."""
import io
import json
import os
import shutil
import struct
import subprocess
import tarfile
import xml.etree.ElementTree as ET
import zipfile

if os.name == "nt":
    cairo_dirs = [
        r"C:\msys64\ucrt64\bin",
        r"C:\Program Files\GTK3-Runtime Win64\bin",
    ]
    path_dirs = os.environ.get("PATH", "").split(os.pathsep)
    cairo_dir = next(
        (
            path
            for path in cairo_dirs + path_dirs
            if os.path.isfile(os.path.join(path, "libcairo-2.dll"))
        ),
        None,
    )
    if cairo_dir and cairo_dir not in path_dirs:
        os.environ["PATH"] = os.pathsep.join([cairo_dir, *path_dirs])

try:
    import cairosvg
    from PIL import Image
except ImportError as exc:
    raise SystemExit(
        "Missing dependency. Install with: pip install cairosvg pillow"
    ) from exc
except OSError as exc:
    if os.name == "nt":
        raise SystemExit(
            "CairoSVG could not load its native Cairo library. Install Cairo "
            "(for example, with MSYS2: pacman -S mingw-w64-ucrt-x86_64-cairo), "
            "add its bin directory (typically C:\\msys64\\ucrt64\\bin) to PATH, "
            "then rerun this script."
        ) from exc
    raise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(ROOT, "manifest.json")
DIST = os.path.join(ROOT, "dist")
WORK = os.path.join(DIST, "_work")

WINDOWS_SLOT_MAP = {
    "normal": "Normal.cur",
    "help": "Help.cur",
    "progress": "Working.ani",
    "wait": "Busy.ani",
    "crosshair": "Precision.cur",
    "text": "Text.cur",
    "pen": "Handwriting.cur",
    "not-allowed": "Unavailable.cur",
    "ns-resize": "Vertical.cur",
    "ew-resize": "Horizontal.cur",
    "nwse-resize": "Diagonal1.cur",
    "nesw-resize": "Diagonal2.cur",
    "move": "Move.cur",
    "alternate": "Alternate.cur",
    "pointer": "Link.cur",
    "location": "Location.cur",
    "person": "Person.cur",
}

ANI_FRAME_SETTINGS = {
    "wait": (12, 6),
    "progress": (16, 5),
}

LINUX_ALIASES = {
    "normal": ["default", "left_ptr", "arrow", "top_left_arrow"],
    "pointer": ["hand", "hand1", "hand2", "pointing_hand"],
    "text": ["xterm", "ibeam"],
    "vertical-text": ["vertical-text"],
    "wait": ["watch", "wait"],
    "progress": ["left_ptr_watch", "half-busy", "progress"],
    "help": ["question_arrow", "whats_this", "help"],
    "not-allowed": ["no-drop", "not-allowed", "forbidden", "circle"],
    "crosshair": ["cross", "crosshair", "tcross"],
    "move": ["fleur", "move", "all-scroll"],
    "ew-resize": ["sb_h_double_arrow", "size_hor", "h_double_arrow", "ew-resize"],
    "ns-resize": ["sb_v_double_arrow", "size_ver", "v_double_arrow", "ns-resize"],
    "nwse-resize": ["size_fdiag", "bd_double_arrow", "nwse-resize"],
    "nesw-resize": ["size_bdiag", "fd_double_arrow", "nesw-resize"],
    "col-resize": ["col-resize", "split_h"],
    "row-resize": ["row-resize", "split_v"],
    "grab": ["openhand", "grab"],
    "grabbing": ["closedhand", "grabbing"],
    "copy": ["copy", "dnd-copy"],
    "alias": ["alias", "link", "dnd-link"],
    "context-menu": ["context-menu"],
    "cell": ["cell", "plus"],
    "zoom-in": ["zoom-in"],
    "zoom-out": ["zoom-out"],
    "all-scroll": ["all-scroll"],
    "right-ptr": ["right_ptr"],
}


def render_png(svg_path: str, size: int) -> bytes:
    return cairosvg.svg2png(url=svg_path, output_width=size, output_height=size)


def render_animated_png(svg_path: str, size: int, cursor_id: str, phase: float) -> bytes:
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.parse(svg_path).getroot()
    animated_nodes = 0
    for element in root.iter():
        class_name = element.attrib.get("class", "")
        if cursor_id == "wait" and class_name.startswith("flow-w-"):
            dasharray, cycle_length = "28 26", 54
        elif cursor_id == "progress" and class_name.startswith("flow-rim"):
            dasharray = "12 50" if class_name.startswith("flow-rim2") else "22 40"
            cycle_length = 62
        else:
            continue
        element.attrib.pop("class")
        element.set("stroke-dasharray", dasharray)
        element.set("stroke-dashoffset", f"{-cycle_length * phase:.3f}")
        animated_nodes += 1

    for element in list(root):
        if element.tag == "{http://www.w3.org/2000/svg}style":
            root.remove(element)
    if not animated_nodes:
        raise ValueError(f"No animation paths found in {svg_path}")

    svg_bytes = ET.tostring(root, encoding="utf-8")
    return cairosvg.svg2png(
        bytestring=svg_bytes, output_width=size, output_height=size
    )


def build_cur(png_bytes_list, sizes, hotspot_32) -> bytes:
    """Write a multi-size Windows .cur file containing PNG-compressed frames."""
    count = len(sizes)
    header = struct.pack("<HHH", 0, 2, count)  # reserved=0, type=2 (.cur), count
    entries = []
    payloads = []
    offset = 6 + 16 * count
    for sz, png_data in zip(sizes, png_bytes_list):
        hx = max(0, min(sz - 1, round(hotspot_32[0] * sz / 32)))
        hy = max(0, min(sz - 1, round(hotspot_32[1] * sz / 32)))
        w = 0 if sz >= 256 else sz
        h = 0 if sz >= 256 else sz
        entries.append(
            struct.pack("<BBBBHHII", w, h, 0, 0, hx, hy, len(png_data), offset)
        )
        payloads.append(png_data)
        offset += len(png_data)
    output = io.BytesIO()
    output.write(header)
    for entry in entries:
        output.write(entry)
    for payload in payloads:
        output.write(payload)
    return output.getvalue()


def write_cur(png_bytes_list, sizes, hotspot_32, out_path: str):
    with open(out_path, "wb") as f:
        f.write(build_cur(png_bytes_list, sizes, hotspot_32))


def riff_chunk(chunk_id: bytes, data: bytes) -> bytes:
    padding = b"\0" if len(data) % 2 else b""
    return chunk_id + struct.pack("<I", len(data)) + data + padding


def riff_list(list_type: bytes, chunks) -> bytes:
    return riff_chunk(b"LIST", list_type + b"".join(chunks))


def write_ani(cur_frames, jif_rate: int, out_path: str):
    frame_count = len(cur_frames)
    if frame_count == 0:
        raise ValueError("An animated cursor requires at least one frame")

    header = struct.pack(
        "<9I", 36, frame_count, frame_count, 0, 0, 0, 0, jif_rate, 1
    )
    rates = struct.pack(f"<{frame_count}I", *([jif_rate] * frame_count))
    frames = [riff_chunk(b"icon", frame) for frame in cur_frames]
    ani_data = (
        b"ACON"
        + riff_chunk(b"anih", header)
        + riff_list(b"fram", frames)
        + riff_chunk(b"rate", rates)
    )
    with open(out_path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", len(ani_data)) + ani_data)


def write_windows_inf(scheme_name: str, out_path: str):
    inf = fr"""[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\Cursors\Schemes","%SCHEME_NAME%",,"%10%\%CUR_DIR%\%pointer%,%10%\%CUR_DIR%\%help%,%10%\%CUR_DIR%\%work%,%10%\%CUR_DIR%\%busy%,%10%\%CUR_DIR%\%cross%,%10%\%CUR_DIR%\%Text%,%10%\%CUR_DIR%\%Hand%,%10%\%CUR_DIR%\%unavailiable%,%10%\%CUR_DIR%\%Vert%,%10%\%CUR_DIR%\%Horz%,%10%\%CUR_DIR%\%Dgn1%,%10%\%CUR_DIR%\%Dgn2%,%10%\%CUR_DIR%\%move%,%10%\%CUR_DIR%\%alternate%,%10%\%CUR_DIR%\%link%,%10%\%CUR_DIR%\%pin%,%10%\%CUR_DIR%\%person%"
HKCU,"Control Panel\Cursors",,"%SCHEME_NAME%"
HKCU,"Control Panel\Cursors","Scheme Source",0x00010001,1
HKCU,"Control Panel\Cursors","Arrow",0x00020000,"%10%\%CUR_DIR%\%pointer%"
HKCU,"Control Panel\Cursors","Help",0x00020000,"%10%\%CUR_DIR%\%help%"
HKCU,"Control Panel\Cursors","AppStarting",0x00020000,"%10%\%CUR_DIR%\%work%"
HKCU,"Control Panel\Cursors","Wait",0x00020000,"%10%\%CUR_DIR%\%busy%"
HKCU,"Control Panel\Cursors","Crosshair",0x00020000,"%10%\%CUR_DIR%\%cross%"
HKCU,"Control Panel\Cursors","IBeam",0x00020000,"%10%\%CUR_DIR%\%Text%"
HKCU,"Control Panel\Cursors","NWPen",0x00020000,"%10%\%CUR_DIR%\%Hand%"
HKCU,"Control Panel\Cursors","No",0x00020000,"%10%\%CUR_DIR%\%unavailiable%"
HKCU,"Control Panel\Cursors","SizeNS",0x00020000,"%10%\%CUR_DIR%\%Vert%"
HKCU,"Control Panel\Cursors","SizeWE",0x00020000,"%10%\%CUR_DIR%\%Horz%"
HKCU,"Control Panel\Cursors","SizeNWSE",0x00020000,"%10%\%CUR_DIR%\%Dgn1%"
HKCU,"Control Panel\Cursors","SizeNESW",0x00020000,"%10%\%CUR_DIR%\%Dgn2%"
HKCU,"Control Panel\Cursors","SizeAll",0x00020000,"%10%\%CUR_DIR%\%move%"
HKCU,"Control Panel\Cursors","UpArrow",0x00020000,"%10%\%CUR_DIR%\%alternate%"
HKCU,"Control Panel\Cursors","Hand",0x00020000,"%10%\%CUR_DIR%\%link%"
HKCU,"Control Panel\Cursors","Pin",0x00020000,"%10%\%CUR_DIR%\%pin%"
HKCU,"Control Panel\Cursors","Person",0x00020000,"%10%\%CUR_DIR%\%person%"

[Scheme.Cur]
"Normal.cur"
"Help.cur"
"Working.ani"
"Busy.ani"
"Precision.cur"
"Text.cur"
"Handwriting.cur"
"Unavailable.cur"
"Vertical.cur"
"Horizontal.cur"
"Diagonal1.cur"
"Diagonal2.cur"
"Move.cur"
"Alternate.cur"
"Link.cur"
"Location.cur"
"Person.cur"

[Strings]
CUR_DIR       = "Cursors\{scheme_name}"
SCHEME_NAME   = "{scheme_name}"
pointer       = "Normal.cur"
help          = "Help.cur"
work          = "Working.ani"
busy          = "Busy.ani"
cross         = "Precision.cur"
Text          = "Text.cur"
Hand          = "Handwriting.cur"
unavailiable  = "Unavailable.cur"
Vert          = "Vertical.cur"
Horz          = "Horizontal.cur"
Dgn1          = "Diagonal1.cur"
Dgn2          = "Diagonal2.cur"
move          = "Move.cur"
alternate     = "Alternate.cur"
link          = "Link.cur"
pin           = "Location.cur"
person        = "Person.cur"
"""
    with open(out_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(inf)



def write_windows_apply_ps1(scheme_name: str, out_path: str):
    ps1 = f"""# Apply {scheme_name} immediately without logging out
$ErrorActionPreference = 'Stop'
$infPath = Join-Path $PSScriptRoot 'install.inf'
Start-Process rundll32.exe -ArgumentList "setupapi,InstallHinfSection DefaultInstall 128 `"$infPath`"" -Wait -Verb RunAs

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CursorRefresh {{
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
}}
"@
[void][CursorRefresh]::SystemParametersInfo(0x0057, 0, [IntPtr]::Zero, 0x03)
Write-Host "Applied {scheme_name}." -ForegroundColor Green
"""
    with open(out_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(ps1)


def build_svg_zip(manifest):
    out_zip = os.path.join(DIST, "FIlide-Cursor-SVG.zip")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(MANIFEST_PATH, "manifest.json")
        for mode in ("light", "dark"):
            mdir = os.path.join(ROOT, "svg", mode)
            for fn in sorted(os.listdir(mdir)):
                if fn.endswith(".svg"):
                    zf.write(os.path.join(mdir, fn), f"{mode}/{fn}")
    print(f"Built {out_zip}")


def build_windows(manifest):
    sizes = [32, 48, 64]
    for mode in ("light", "dark"):
        label = "Light" if mode == "light" else "Dark"
        scheme_name = f"FIlide Cursor {label}"
        win_dir = os.path.join(WORK, f"windows-{mode}")
        os.makedirs(win_dir, exist_ok=True)
        for cur in manifest["cursors"]:
            cid = cur["id"]
            if cid not in WINDOWS_SLOT_MAP:
                continue
            svg_file = os.path.join(ROOT, "svg", mode, f"{cid}.svg")
            out_file = os.path.join(win_dir, WINDOWS_SLOT_MAP[cid])
            if cid in ANI_FRAME_SETTINGS:
                frame_count, jif_rate = ANI_FRAME_SETTINGS[cid]
                cur_frames = []
                for frame in range(frame_count):
                    phase = frame / frame_count
                    pngs = [
                        render_animated_png(svg_file, sz, cid, phase)
                        for sz in sizes
                    ]
                    cur_frames.append(build_cur(pngs, sizes, cur["hotspot"]))
                write_ani(cur_frames, jif_rate, out_file)
            else:
                pngs = [render_png(svg_file, sz) for sz in sizes]
                write_cur(pngs, sizes, cur["hotspot"], out_file)
        write_windows_inf(scheme_name, os.path.join(win_dir, "install.inf"))
        write_windows_apply_ps1(scheme_name, os.path.join(win_dir, "apply.ps1"))
        out_zip = os.path.join(DIST, f"FIlide-Cursor-Windows-{label}.zip")
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in sorted(os.listdir(win_dir)):
                zf.write(os.path.join(win_dir, fn), fn)
        print(f"Built {out_zip}")


def build_linux(manifest):
    if shutil.which("xcursorgen") is None:
        print("Skipping Linux Xcursor build: xcursorgen not installed")
        return
    sizes = [24, 32, 48]
    bundle_root = os.path.join(WORK, "linux")
    for mode in ("light", "dark"):
        label = "Light" if mode == "light" else "Dark"
        theme_dir = os.path.join(bundle_root, f"FIlide-Cursor-{label}")
        cur_dir = os.path.join(theme_dir, "cursors")
        os.makedirs(cur_dir, exist_ok=True)
        with open(os.path.join(theme_dir, "index.theme"), "w", encoding="utf-8") as f:
            f.write(f"[Icon Theme]\nName=FIlide Cursor {label}\nComment=Minimal rounded cursor theme\n")
        for cur in manifest["cursors"]:
            cid = cur["id"]
            svg_file = os.path.join(ROOT, "svg", mode, f"{cid}.svg")
            cfg_lines = []
            if cid in ANI_FRAME_SETTINGS:
                frame_count, jif_rate = ANI_FRAME_SETTINGS[cid]
                delay_ms = max(1, round(jif_rate * 1000 / 60))
                for sz in sizes:
                    hx = max(0, min(sz - 1, round(cur["hotspot"][0] * sz / 32)))
                    hy = max(0, min(sz - 1, round(cur["hotspot"][1] * sz / 32)))
                    for frame in range(frame_count):
                        phase = frame / frame_count
                        png_path = os.path.join(WORK, f"{mode}-{cid}-{sz}-{frame:02d}.png")
                        with open(png_path, "wb") as pf:
                            pf.write(render_animated_png(svg_file, sz, cid, phase))
                        cfg_lines.append(f"{sz} {hx} {hy} {png_path} {delay_ms}")
            else:
                for sz in sizes:
                    png_path = os.path.join(WORK, f"{mode}-{cid}-{sz}.png")
                    with open(png_path, "wb") as pf:
                        pf.write(render_png(svg_file, sz))
                    hx = max(0, min(sz - 1, round(cur["hotspot"][0] * sz / 32)))
                    hy = max(0, min(sz - 1, round(cur["hotspot"][1] * sz / 32)))
                    cfg_lines.append(f"{sz} {hx} {hy} {png_path}")
            cfg_path = os.path.join(WORK, f"{mode}-{cid}.cursor")
            with open(cfg_path, "w", encoding="utf-8") as cf:
                cf.write("\n".join(cfg_lines) + "\n")
            out_file = os.path.join(cur_dir, cid)
            subprocess.run(["xcursorgen", cfg_path, out_file], check=True)
            for alias in LINUX_ALIASES.get(cid, []):
                link_path = os.path.join(cur_dir, alias)
                if alias != cid and not os.path.exists(link_path):
                    os.symlink(cid, link_path)

    out_tar = os.path.join(DIST, "FIlide-Cursor-Linux-Xcursor.tar.gz")
    with tarfile.open(out_tar, "w:gz") as tf:
        for mode in ("light", "dark"):
            label = "Light" if mode == "light" else "Dark"
            d = os.path.join(bundle_root, f"FIlide-Cursor-{label}")
            tf.add(d, arcname=f"FIlide-Cursor-{label}")
    print(f"Built {out_tar}")


def main():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(WORK, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    build_svg_zip(manifest)
    build_windows(manifest)
    build_linux(manifest)
    shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
