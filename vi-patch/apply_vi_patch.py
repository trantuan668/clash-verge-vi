#!/usr/bin/env python3
"""Áp bản dịch tiếng Việt cho Clash Verge Rev (idempotent).

Dùng sau khi cập nhật source lên tag mới:
    python vi-patch/apply_vi_patch.py --repo E:\\ClashVerge-vn            # áp patch + báo cáo
    python vi-patch/apply_vi_patch.py --repo E:\\ClashVerge-vn --autofill # điền tạm tiếng Anh cho key mới
    python vi-patch/apply_vi_patch.py --repo E:\\ClashVerge-vn --check    # chỉ kiểm tra, không ghi
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

import sys

# Windows runner/PowerShell có thể dùng codepage cp1252 -> in tiếng Việt sẽ lỗi.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

PATCH_DIR = Path(__file__).resolve().parent


def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            out.update(flatten(value, f"{prefix}.{key}" if prefix else key))
    else:
        out[prefix] = obj
    return out


def merge_flat(target: dict, additions: dict):
    """Gộp các key dạng 'a.b.c' (giá trị lá) vào dict lồng nhau."""
    for key, value in additions.items():
        node = target
        parts = key.split(".")
        for part in parts[:-1]:
            child = node.get(part)
            if not isinstance(child, dict):
                child = {}
                node[part] = child
            node = child
        node[parts[-1]] = value


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


class Report:
    def __init__(self):
        self.changed = []
        self.skipped = []

    def change(self, label):
        self.changed.append(label)

    def skip(self, label):
        self.skipped.append(label)


def patch_text(path: Path, transform, label: str, report: Report, check: bool):
    if not path.exists():
        report.skip(f"{label} (không tìm thấy {path.name})")
        return
    original = read(path)
    updated = transform(original)
    if updated == original:
        report.skip(f"{label} (đã áp trước đó)")
        return
    report.change(label)
    if not check:
        path.write_text(updated, encoding="utf-8", newline="\n")
def patch_i18n_ts(text: str) -> str:
    match = re.search(r"export const supportedLanguages = \[(.*?)\]", text, re.S)
    has_vi = bool(match and re.search(r"['\"]vi['\"]", match.group(1)))
    if not has_vi:
        text = re.sub(
            r"(export const supportedLanguages = \[)",
            r"\1\n  'vi',",
            text,
            count=1,
        )
    return re.sub(
        r"export const FALLBACK_LANGUAGE = '[^']*'",
        "export const FALLBACK_LANGUAGE = 'vi'",
        text,
        count=1,
    )


def patch_language_label(text: str) -> str:
    if "vi: 'Tiếng Việt'" in text:
        return text
    return re.sub(
        r"(const labels: \{ \[key: string\]: string \} = \{)",
        r"\1\n    vi: 'Tiếng Việt',",
        text,
        count=1,
    )


def patch_rust_default(text: str) -> str:
    text = re.sub(
        r'const DEFAULT_LANGUAGE: &str = "[^"]*";',
        'const DEFAULT_LANGUAGE: &str = "vi";',
        text,
        count=1,
    )
    return re.sub(
        r'i18n!\("locales", fallback = "[^"]*"\);',
        'i18n!("locales", fallback = "vi");',
        text,
        count=1,
    )


def patch_updater_nsis(text: str) -> str:
    if '"vi" =>' in text:
        return text
    match = re.search(r'\n(\s*)"ru" => "1049",[^\n]*', text)
    if not match:
        return text
    insert = '\n' + match.group(1) + '"vi" => "1066", // Vietnamese'
    return text[: match.end()] + insert + text[match.end():]


def patch_updater_config(text: str, pubkey: str | None, slug: str | None) -> str:
    """Ghi pubkey + endpoints (mirror trước, GitHub trực tiếp sau) vào tauri.conf."""
    if pubkey:
        text = re.sub(r'"pubkey":\s*"[^"]*"', '"pubkey": "' + pubkey + '"', text, count=1)
    if slug:
        direct = f"https://github.com/{slug}/releases/download/updater/update.json"
        mirror = f"https://gh-proxy.org/{direct}"
        endpoints = f'"endpoints": ["{mirror}", "{direct}"]'
        text = re.sub(r'(?s)"endpoints":\s*\[.*?\]', endpoints, text, count=1)
    return text


def patch_tauri_conf(text: str, artifacts: str) -> str:
    target = artifacts.lower()
    source = "false" if target == "true" else "true"
    return text.replace(
        f'"createUpdaterArtifacts": {source}',
        f'"createUpdaterArtifacts": {target}',
    )


def copy_locales(repo: Path, report: Report, check: bool, overwrite: bool = False):
    src_root = PATCH_DIR / "src" / "locales" / "vi"
    dst_root = repo / "src" / "locales" / "vi"
    if not check:
        dst_root.mkdir(parents=True, exist_ok=True)
    for src in sorted(src_root.glob("*.json")):
        dst = dst_root / src.name
        if dst.exists():
            if read(dst) == read(src):
                continue
            if not overwrite:
                report.skip(f"src/locales/vi/{src.name} (giữ bản của upstream)")
                continue
        report.change(f"src/locales/vi/{src.name}")
        if not check:
            shutil.copyfile(src, dst)

    src_yml = PATCH_DIR / "crates" / "clash-verge-i18n" / "locales" / "vi.yml"
    dst_yml = repo / "crates" / "clash-verge-i18n" / "locales" / "vi.yml"
    if src_yml.exists():
        if dst_yml.exists() and read(dst_yml) == read(src_yml):
            return
        if dst_yml.exists() and not overwrite:
            report.skip("crates/clash-verge-i18n/locales/vi.yml (giữ bản của upstream)")
            return
        report.change("crates/clash-verge-i18n/locales/vi.yml")
        if not check:
            dst_yml.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_yml, dst_yml)

def check_coverage(repo: Path, autofill: bool, check: bool) -> int:
    en_dir = repo / "src" / "locales" / "en"
    vi_dir = repo / "src" / "locales" / "vi"
    if not en_dir.is_dir() or not vi_dir.is_dir():
        print("[coverage] Bỏ qua: thiếu thư mục locales/en hoặc locales/vi")
        return 0

    total_missing = 0
    filled = 0
    for en_file in sorted(en_dir.glob("*.json")):
        en_flat = flatten(json.loads(read(en_file)))
        vi_file = vi_dir / en_file.name
        if not vi_file.exists():
            print(f"[coverage] THIẾU FILE dịch: {en_file.name}")
            total_missing += len(en_flat)
            continue
        vi_obj = json.loads(read(vi_file))
        vi_flat = flatten(vi_obj)
        missing = sorted(set(en_flat) - set(vi_flat))
        extra = sorted(set(vi_flat) - set(en_flat))
        if missing:
            total_missing += len(missing)
            preview = ", ".join(missing[:5])
            tail = " ..." if len(missing) > 5 else ""
            print(f"[coverage] {en_file.name}: thiếu {len(missing)} key -> {preview}{tail}")
            if autofill and not check:
                merge_flat(vi_obj, {key: en_flat[key] for key in missing})
                vi_file.write_text(
                    json.dumps(vi_obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                    newline="\n",
                )
                filled += len(missing)
        if extra:
            print(f"[coverage] {en_file.name}: {len(extra)} key không còn dùng (bỏ qua)")

    if filled:
        print(f"[coverage] Đã điền tạm tiếng Anh cho {filled} key mới -> nên dịch lại sau.")
    if total_missing == 0:
        print("[coverage] OK: bản dịch phủ đủ 100% key của en.")
    return total_missing


def main():
    parser = argparse.ArgumentParser(description="Áp bản dịch tiếng Việt cho Clash Verge Rev")
    parser.add_argument("--repo", default=str(PATCH_DIR.parent), help="Đường dẫn source repo")
    parser.add_argument("--autofill", action="store_true", help="Điền tiếng Anh cho key mới")
    parser.add_argument("--check", action="store_true", help="Chỉ kiểm tra, không ghi file")
    parser.add_argument(
        "--overwrite-locales",
        action="store_true",
        help="Ghi đè locale vi kể cả khi upstream đã có (mặc định: giữ bản upstream)",
    )
    parser.add_argument(
        "--updater-artifacts",
        choices=["true", "false"],
        default="false",
        help="Bật/tắt createUpdaterArtifacts (true khi phát hành kênh update riêng)",
    )
    parser.add_argument(
        "--pubkey-file",
        default=r"E:\keys\clash-verge-vi.key.pub",
        help="File public key (base64) để nhúng vào app",
    )
    parser.add_argument(
        "--channel-file",
        default=None,
        help="File JSON {\"repo\": \"owner/name\"} (mặc định <repo>/.update-channel.json)",
    )
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    report = Report()

    copy_locales(repo, report, args.check, overwrite=args.overwrite_locales)
    patch_text(
        repo / "src" / "services" / "i18n.ts",
        patch_i18n_ts,
        "src/services/i18n.ts",
        report,
        args.check,
    )
    patch_text(
        repo / "src" / "components" / "setting" / "setting-verge-basic.tsx",
        patch_language_label,
        "src/components/setting/setting-verge-basic.tsx",
        report,
        args.check,
    )
    patch_text(
        repo / "crates" / "clash-verge-i18n" / "src" / "lib.rs",
        patch_rust_default,
        "crates/clash-verge-i18n/src/lib.rs",
        report,
        args.check,
    )
    patch_text(
        repo / "src-tauri" / "src" / "core" / "updater.rs",
        patch_updater_nsis,
        "src-tauri/src/core/updater.rs",
        report,
        args.check,
    )
    pubkey = None
    pubkey_path = Path(args.pubkey_file) if args.pubkey_file else None
    if pubkey_path and pubkey_path.exists():
        pubkey = read(pubkey_path).strip()

    channel_path = Path(args.channel_file) if args.channel_file else repo / ".update-channel.json"
    slug = None
    if channel_path.exists():
        try:
            slug = (json.loads(read(channel_path)) or {}).get("repo")
        except (ValueError, TypeError):
            slug = None

    def _conf(text: str) -> str:
        text = patch_updater_config(text, pubkey, slug)
        return patch_tauri_conf(text, args.updater_artifacts)

    patch_text(
        repo / "src-tauri" / "tauri.conf.json",
        _conf,
        "src-tauri/tauri.conf.json",
        report,
        args.check,
    )

    print(f"\n[apply] Thay đổi: {len(report.changed)} file")
    for item in report.changed:
        print(f"  + {item}")
    if report.skipped:
        print(f"[apply] Bỏ qua: {len(report.skipped)} file")
        for item in report.skipped:
            print(f"  = {item}")

    print()
    check_coverage(repo, args.autofill, args.check)


if __name__ == "__main__":
    main()

