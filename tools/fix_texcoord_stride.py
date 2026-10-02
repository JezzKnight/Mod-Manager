#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ZZZ mod texcoord-buffer repair tool.

Background
----------
A texture-coord vertex buffer in the current ZZZ build uses a 20-byte stride:

    offset 0  (4B)  COLOR       R8G8B8A8_UNORM
    offset 4  (4B)  TEXCOORD0   R16G16_FLOAT   <- diffuse UV  (the important one)
    offset 8  (8B)  TEXCOORD1   R32G32_FLOAT   <- uv1, rarely used
    offset 16 (4B)  TEXCOORD2   R16G16_FLOAT   <- lightmap UV

Some tool (observed 2026-08-02, epoch 1785950405) rewrote these files to an
8-byte stride, keeping only the *tail* 4 bytes of each 20-byte vertex and
padding the front with zeros/colour.  The side effect is fatal: the shader
still reads TEXCOORD0 from offset 4 -- which now lands on the surviving
lightmap UV -- so the diffuse texture gets sampled with lightmap coordinates
and the mesh shows "some other texture smeared on it".

The lost TEXCOORD0 data cannot be invented, but it can be restored from any
intact source for the *same mesh*: another copy of the mod, or a 3DMigoto
FrameAnalysis ``vb1=<hash>`` dump (both are raw stride-20 vertex data).

Usage
-----
    # 1) report every suspected buffer under one or more roots
    python tools/fix_texcoord_stride.py scan "E:/XXMI Launcher/ZZMI/Mods/ModList/格莉丝"

    # 2) repair, dry run (nothing is written)
    python tools/fix_texcoord_stride.py fix  "E:/.../ModList/格莉丝" --donor "E:/.../GraceHotProblems@v1"

    # 3) repair for real
    python tools/fix_texcoord_stride.py fix  "E:/.../ModList/格莉丝" --donor "E:/.../GraceHotProblems@v1" --apply

A donor is any file/folder containing raw stride-20 texcoord buffers (a known
good ``*.buf``, or a FrameAnalysis ``vb1=*`` dump).  A donor is only accepted
when its lightmap channel (offset 16) matches the damaged file's surviving
tail for >= 99 % of vertices -- that proves the vertex ordering is the same
mesh and prevents writing garbage.

Every file the tool touches is backed up next to the original with a
``.before_uvfix`` suffix.
"""

from __future__ import annotations

import argparse
import functools
import os
import shutil
import struct
import sys

STRIDE_GOOD = 20
STRIDE_BROKEN = 8
OFF_COLOR = 0
OFF_UV0 = 4
OFF_UV1 = 8
OFF_LIGHT = 16
DONOR_MATCH_MIN = 0.99

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover - older interpreters
    pass


# --------------------------------------------------------------------------- #
# ini parsing
# --------------------------------------------------------------------------- #
@functools.lru_cache(maxsize=256)
def parse_ini(path):
    """Return [(section_name, {key: value})] preserving order."""
    sections = []
    try:
        text = open(path, "rb").read().decode("utf-8-sig", "replace")
    except OSError:
        return sections
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            sections.append((s[1:-1], {}))
            continue
        if not sections or s.startswith(";") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        sections[-1][1][k.strip().lower()] = v.strip()
    return sections


def vb1_resource_names(ini_path):
    """Resource names bound as vb1 anywhere in the ini.

    Only these are texture-coordinate buffers; a stride-8 *blend* buffer
    (bound as vb2) also looks like "small floats" and must not be repaired.
    """
    names = set()
    for _section, kv in parse_ini(ini_path):
        v = kv.get("vb1", "").strip()
        if v and v.lower() != "null":
            names.add(v.lower())
    return names


def buffer_resources(ini_path):
    """Yield (resname, stride:int|None, abspath) for every Buffer resource."""
    base = os.path.dirname(ini_path)
    for name, kv in parse_ini(ini_path):
        if kv.get("type", "").lower() != "buffer":
            continue
        fn = kv.get("filename")
        if not fn:
            continue
        path = os.path.join(base, fn.replace("\\", "/"))
        if not os.path.isfile(path):
            continue
        try:
            stride = int(kv.get("stride", ""))
        except ValueError:
            stride = None
        yield name, stride, path


def iter_inis(root):
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if fn.lower().endswith(".ini") and not fn.upper().startswith("DISABLED_BACKUP"):
                yield os.path.join(dirpath, fn)


# --------------------------------------------------------------------------- #
# damage fingerprint
# --------------------------------------------------------------------------- #
def read_halves(data, offset, count, stride):
    out = []
    for i in range(count):
        out.append(struct.unpack_from("<2e", data, i * stride + offset))
    return out


def in_unit_uv(pair, slack=0.05):
    u, v = pair
    return (u == u) and (v == v) and -slack <= u <= 1 + slack and -slack <= v <= 1 + slack


def sibling_position_count(ini_path, exclude_path, verts):
    """Does the same ini declare a 40-byte buffer with exactly this vertex count?"""
    for _name, stride, path in buffer_resources(ini_path):
        if path == exclude_path or stride != 40:
            continue
        size = os.path.getsize(path)
        if size % 40 == 0 and size // 40 == verts:
            return True
    return False


def inspect(path, stride, ini_path=None, used_as_vb1=False):
    """Return a dict describing a candidate buffer.

    The fingerprint is structural and semantic, not cosmetic: a texcoord
    buffer in this build is 20 bytes/vertex, and it is bound as vb1.  So a
    resource that is (a) bound as vb1 (anywhere in the mod, not necessarily in
    the same ini -- XXMI splits a mod over several files), (b) declared with an
    8-byte stride and (c) whose vertex count agrees with the mesh's 40-byte
    Position buffer is a truncated texcoord buffer -- regardless of what the
    padding bytes hold (they are the leftover COLOR channel, so they are *not*
    reliably zero).
    """
    size = os.path.getsize(path)
    info = {"path": path, "size": size, "stride": stride, "damaged": False,
            "used_as_vb1": used_as_vb1}
    if stride != STRIDE_BROKEN or size == 0 or size % STRIDE_BROKEN:
        return info
    if not used_as_vb1:
        return info
    data = open(path, "rb").read()
    n = size // STRIDE_BROKEN
    tail = read_halves(data, OFF_UV0, n, STRIDE_BROKEN)
    tail_ok = sum(1 for p in tail if in_unit_uv(p)) / n
    front_zero = sum(1 for i in range(n) if data[i * 8:i * 8 + 4] == b"\x00" * 4) / n
    info.update(verts=n, tail_uv_ratio=tail_ok, front_zero_ratio=front_zero)
    info["sibling_ok"] = sibling_position_count(ini_path, path, n)
    info["damaged"] = tail_ok >= 0.90 and info["sibling_ok"]
    return info


# --------------------------------------------------------------------------- #
# donors
# --------------------------------------------------------------------------- #
def donor_candidates(donor_paths):
    """Yield every plausible raw stride-20 vertex buffer under the given paths."""
    for p in donor_paths:
        if os.path.isfile(p):
            yield p
            continue
        for dirpath, _dirnames, filenames in os.walk(p):
            for fn in filenames:
                if fn.lower().endswith((".buf", ".dmp")):
                    yield os.path.join(dirpath, fn)


def load_donor(path, verts, damaged_tail):
    """Return donor bytes if it is a stride-20 buffer with matching vertex order."""
    size = os.path.getsize(path)
    if size % STRIDE_GOOD or size // STRIDE_GOOD != verts:
        return None, "vertex count differs (%s vs %s)" % (size // STRIDE_GOOD if size % STRIDE_GOOD == 0 else "?", verts)
    data = open(path, "rb").read()
    donor_light = read_halves(data, OFF_LIGHT, verts, STRIDE_GOOD)
    hits = sum(1 for a, b in zip(donor_light, damaged_tail) if a == b)
    ratio = hits / verts
    if ratio < DONOR_MATCH_MIN:
        return None, "lightmap channel mismatch (%.1f%% of vertices)" % (ratio * 100)
    return data, "ok"


def rebuild(donor, damaged, verts):
    """Splice channels into a stride-20 buffer, keeping the damaged lightmap UV.

    COLOR, TEXCOORD0 and TEXCOORD1 come from the donor; TEXCOORD2 (the only
    channel the truncation preserved) is taken from the damaged file, so a mod
    that ever had its own lightmap UV keeps it.
    """
    out = bytearray(verts * STRIDE_GOOD)
    for i in range(verts):
        d = i * STRIDE_GOOD
        out[d:d + OFF_LIGHT] = donor[d:d + OFF_LIGHT]
        out[d + OFF_LIGHT:d + OFF_LIGHT + 4] = damaged[i * STRIDE_BROKEN + 4:i * STRIDE_BROKEN + 8]
    return bytes(out)


# --------------------------------------------------------------------------- #
# ini patching
# --------------------------------------------------------------------------- #
def patch_stride(ini_path, resname, apply):
    """Rewrite `stride = 8` to `stride = 20` inside [resname]."""
    raw = open(ini_path, "rb").read()
    text = raw.decode("utf-8")
    lines = text.splitlines()
    inside = False
    changed = False
    for idx, line in enumerate(lines):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            inside = s[1:-1].lower() == resname.lower()
            continue
        if inside and s.replace(" ", "").lower().startswith("stride="):
            if s.replace(" ", "") == "stride=8":
                lines[idx] = "stride = 20"
                changed = True
                break
    if changed and apply:
        shutil.copy2(ini_path, ini_path + ".before_uvfix")
        open(ini_path, "wb").write(("\r\n".join(lines) + "\r\n").encode("utf-8"))
    return changed


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def iter_damaged(root):
    """Yield (mod_folder, ini, resname, path, info) for every damaged buffer.

    The vb1 references are collected per mod folder, because XXMI splits a mod
    over several inis -- the resource definition and the ``vb1 =`` binding may
    live in different files.
    """
    inis_all = list(iter_inis(root))
    for mod in sorted(os.listdir(root)):
        modpath = os.path.join(root, mod)
        if not os.path.isdir(modpath):
            continue
        inis = list(iter_inis(modpath))
        vb1names = set()
        for i in inis:
            vb1names |= vb1_resource_names(i)
        if not vb1names:  # unusual layout: fall back to the whole root
            for i in inis_all:
                vb1names |= vb1_resource_names(i)
        for ini in inis:
            for resname, stride, path in buffer_resources(ini):
                info = inspect(path, stride, ini, resname.lower() in vb1names)
                if info["damaged"]:
                    yield mod, ini, resname, path, info


def cmd_scan(args):
    total = 0
    for root in args.roots:
        if not os.path.isdir(root):
            print("跳过（不存在）:", root)
            continue
        print("=" * 100)
        print("扫描:", root)
        for _mod, ini, resname, path, info in iter_damaged(root):
            total += 1
            print("  ! %s" % os.path.relpath(path, root))
            print("      ini      : %s  [%s]" % (os.path.relpath(ini, root), resname))
            print("      声明步长 : %s   推断顶点数: %s" % (info["stride"], info["verts"]))
            print("      尾部UV有效 %.1f%%   前4字节为0 %.1f%%" % (info["tail_uv_ratio"] * 100, info["front_zero_ratio"] * 100))
            print("      40字节位置缓冲顶点数一致: %s" % ("是" if info["sibling_ok"] else "否"))
            print("      期望大小 : %s 字节（步长20）  当前: %s" % (info["verts"] * STRIDE_GOOD, info["size"]))
    print("=" * 100)
    print("共发现 %d 个疑似被截断的 UV 缓冲。" % total)
    if not total:
        print("没有发现损伤。")
    return 0


def cmd_fix(args):
    donors = list(donor_candidates(args.donor or []))
    if args.donor:
        for p in args.donor:
            if not os.path.exists(p):
                print("警告: donor 路径不存在 ->", p)
        print("donor 候选文件: %d 个" % len(donors))
    fixed = skipped = 0
    for root in args.roots:
        if not os.path.isdir(root):
            continue
        for _mod, ini, resname, path, info in iter_damaged(root):
            verts = info["verts"]
            damaged = open(path, "rb").read()
            tail = read_halves(damaged, OFF_UV0, verts, STRIDE_BROKEN)
            donor_data = donor_used = None
            for cand in donors:
                if os.path.abspath(cand) == os.path.abspath(path):
                    continue
                data, _why = load_donor(cand, verts, tail)
                if data:
                    donor_data, donor_used = data, cand
                    break
            label = os.path.relpath(path, root)
            if not donor_data:
                skipped += 1
                print("  - 跳过 %s" % label)
                print("      找不到可用的 donor（需要 %d 顶点、步长20 的原始缓冲）" % verts)
                continue
            new = rebuild(donor_data, damaged, verts)
            # sanity: the rebuilt lightmap channel must equal the surviving one
            check = read_halves(new, OFF_LIGHT, verts, STRIDE_GOOD) == tail
            print("  + %s" % label)
            print("      donor    : %s" % donor_used)
            print("      重建 %d 顶点 x 20 字节 = %d 字节" % (verts, len(new)))
            print("      光照图通道校验: %s" % ("通过" if check else "失败(!)"))
            if not check:
                skipped += 1
                continue
            if args.apply:
                shutil.copy2(path, path + ".stride8_broken")
                open(path, "wb").write(new)
                patched = patch_stride(ini, resname, True)
                print("      已写入（备份 .stride8_broken）   ini 步长已改: %s" % patched)
            else:
                print("      [演练] 未写入。加 --apply 执行。")
            fixed += 1
    print("-" * 100)
    print("可修复 %d 个，跳过 %d 个。" % (fixed, skipped))
    if skipped:
        print("跳过项说明：该缓冲的漫反射 UV 已丢失，且本地没有同网格的完好副本。")
        print("可从以下来源补一个 donor 后重跑：")
        print("  1) 重新下载原 MOD（解压出的 .buf 即 donor）")
        print("  2) 3DMigoto FrameAnalysis 的 vb1=<hash> 转储 .buf")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="ZZZ MOD 头部 UV 缓冲(步长20被截断为8)修复工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="扫描并报告损伤")
    p_scan.add_argument("roots", nargs="+", help="MOD 根目录")
    p_scan.set_defaults(func=cmd_scan)

    p_fix = sub.add_parser("fix", help="用 donor 重建被截断的缓冲")
    p_fix.add_argument("roots", nargs="+", help="MOD 根目录")
    p_fix.add_argument("--donor", nargs="*", default=[], help="完好缓冲所在目录/文件（可多个）")
    p_fix.add_argument("--apply", action="store_true", help="真正写入（默认只演练）")
    p_fix.set_defaults(func=cmd_fix)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
