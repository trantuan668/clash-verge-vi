# Clash Verge Rev — kênh phát hành tiếng Việt (tự động)

Repo này **không chứa source Clash Verge**. Nó chỉ chứa:

- `vi-patch/` — bản dịch tiếng Việt + script áp patch (locale, menu khay, NSIS language id, pubkey/endpoint).
- `scripts-vi/ci-release.mjs` — tính version kế tiếp và phát hành release + `update.json`.
- `.github/workflows/build-vi.yml` — CI tự động.
- `state/last-upstream.txt` — upstream tag đã build gần nhất (CI tự commit).

## Cách hoạt động

```
schedule (mỗi 6 giờ) hoặc bấm Run workflow
        │
        ├─ lấy upstream release mới nhất (clash-verge-rev/clash-verge-rev)
        ├─ nếu trùng state/last-upstream.txt  -> dừng
        ├─ checkout upstream đúng tag vào app/
        ├─ áp vi-patch (locale vi, mặc định tiếng Việt, pubkey + endpoint cập nhật)
        ├─ build Windows x64 có ký (TAURI_SIGNING_PRIVATE_KEY)
        └─ tạo release vX.Y.Z + upload exe/.sig + cập nhật release `updater/update.json`
                 │
                 └─ app đang cài tự thấy bản mới → tải → verify chữ ký → cài → vẫn tiếng Việt
```

## Secrets bắt buộc (Settings → Secrets and variables → Actions)

| Secret | Giá trị |
|---|---|
| `TAURI_SIGNING_PRIVATE_KEY` | Nội dung file `clash-verge-vi.key` (chuỗi base64, 348 ký tự) |
| `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` | Mật khẩu của khoá ký |

`GITHUB_TOKEN` được dùng tự động (workflow có `permissions: contents: write`).

## Chạy thủ công

```powershell
gh workflow run build-vi.yml -R trantuan668/clash-verge-vi -f upstream_tag=v2.5.10
gh run watch -R trantuan668/clash-verge-vi
```

Bỏ `-f upstream_tag=...` để CI tự lấy bản mới nhất.

## Quy ước version

- Nếu version upstream **lớn hơn** mọi bản đã phát hành → dùng đúng version upstream.
- Nếu không (kênh tiếng Việt đang đi trước, hoặc build lại cùng bản) → tự tăng patch của bản cao nhất.
- Vì vậy version trong app có thể là `2.5.15` trong khi upstream là `2.5.10`; phần notes của release ghi rõ upstream gốc.

## Endpoint cập nhật trong app

`vi-patch/channel.json` quy định repo phát hành. Script áp patch sẽ ghi vào `tauri.conf.json`:

```
endpoints = [
  "https://gh-proxy.org/https://github.com/<repo>/releases/download/updater/update.json",
  "https://github.com/<repo>/releases/download/updater/update.json"
]
```

Mirror đứng trước vì `github.com` trực tiếp không ổn định từ mạng VN; code updater cũng tự thêm
mirror cho URL tải installer khi URL là `github.com`.

## Lưu ý an toàn

- **Không** commit khoá riêng. Khoá nằm trong GitHub Secrets + bản offline của bạn.
- Repo phải **public** để app tải được manifest/installer (updater không gửi token).
- Mất khoá ⇒ không thể phát hành update nữa; lộ khoá ⇒ người khác ký được update ⇒ phải thu hồi
  (đổi khoá + phát hành bản mới buộc cài tay).
