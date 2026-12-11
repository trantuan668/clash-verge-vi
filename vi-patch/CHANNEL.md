# Kênh cập nhật riêng (GitHub) — đã cấu hình sẵn

## Thông tin kênh

| Mục | Giá trị |
|---|---|
| Repo phát hành | `trantuan668/clash-verge-vi` (public) |
| Manifest | `https://github.com/trantuan668/clash-verge-vi/releases/download/updater/update.json` |
| Endpoint trong app (mirror trước, direct sau) | `https://gh-proxy.org/https://github.com/.../update.json` + `https://github.com/.../update.json` |
| Khoá ký | `E:\keys\clash-verge-vi.key` (+ `clash-verge-vi.password.txt`) |
| Public key nhúng vào app | `src-tauri/tauri.conf.json` → `plugins.updater.pubkey` |
| Thư mục cài chuẩn | `E:\ClashVerge\Clash Verge\clash-verge.exe` (auto-update ghi vào đây) |

> Vì sao có mirror: `github.com` trực tiếp không ổn định từ mạng VN (silent updater báo
> `error sending request`), trong khi `https://gh-proxy.org/<url github>` trả 200.
> Code trong `src-tauri/src/core/updater.rs` tự thêm mirror cho **URL tải** khi URL là github.com,
> còn **manifest** phải khai báo mirror ngay trong `endpoints`.

## Phát hành bản mới (mỗi lần)

```powershell
# Tự tăng patch version + build có ký + publish release + cập nhật update.json
E:\ClashVerge-vn\release-vi.ps1

# hoặc chỉ định version / chỉ phát hành lại artifacts đã build
E:\ClashVerge-vn\release-vi.ps1 -Version 2.5.15
E:\ClashVerge-vn\release-vi.ps1 -SkipBuild
```

Script làm 6 bước:

1. Áp `vi-patch` (locale + 6 điểm code) với `--updater-artifacts true`.
2. Tăng version ở `Cargo.toml`, `src-tauri/Cargo.toml`, `package.json`, `src-tauri/tauri.conf.json`.
3. `pnpm build` với `TAURI_SIGNING_PRIVATE_KEY` (+ password) → sinh `*-setup.exe` và `*-setup.exe.sig`.
4. `gh release create vX.Y.Z` + upload exe/sig.
5. Lấy **tên asset thật** từ GitHub (GitHub đổi space → dấu chấm) rồi sinh `update.json`.
6. Upload `update.json` vào release tag `updater` (`--clobber`).

Sau đó app đang chạy sẽ tự phát hiện trong vòng ~10 giây sau khi khởi động lại, tải, xác thực chữ ký và cài.

## Lưu ý an toàn

- **Backup** `E:\keys\clash-verge-vi.key` + file mật khẩu ra ngoài máy (Bitwarden/USB offline).
  Mất khoá ⇒ không thể phát hành update nữa; lộ khoá ⇒ người khác ký được update cho máy bạn.
- Không commit `.update-channel.json`/khoá vào repo công khai.
- Repo phải **public** (updater không gửi token).
- Mỗi bản phát hành phải **tăng version**, nếu không app coi là "đã mới nhất".
- Đổi `identifier` sẽ làm mất `%APPDATA%\io.github.clash-verge-rev.clash-verge-rev` (profiles, cấu hình).

## Trạng thái đã kiểm chứng (2026-12-11)

- `v2.5.11`, `v2.5.12`, `v2.5.13`, `v2.5.14` đã phát hành, có `.sig`.
- App 2.5.13 nhận `update available: v2.5.14` → tải (11 giây) → `Installing update v2.5.14...`
  → khởi động lại với `Version: 2.5.14`, giao diện vẫn tiếng Việt.
- Log sau cập nhật: `Silent updater: no update available`.
