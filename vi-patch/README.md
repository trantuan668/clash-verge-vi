# vi-patch — Bản dịch tiếng Việt cho Clash Verge Rev

Thư mục này giữ **toàn bộ phần tiếng Việt** tách khỏi source, để áp lại được sau mỗi lần
cập nhật Clash Verge Rev mà không phải dịch lại.

## Nội dung

```
vi-patch/
├─ apply_vi_patch.py                     # script áp patch (idempotent)
├─ src/locales/vi/*.json                 # 10 file dịch UI (949 chuỗi)
└─ crates/clash-verge-i18n/locales/vi.yml # menu khay + thông báo hệ thống
```

Script sẽ làm 2 việc:

1. Copy `vi-patch/src/locales/vi` và `vi.yml` vào source.
2. Vá 6 điểm code (chỉ khi chưa vá):
   - `src/services/i18n.ts` → thêm `'vi'` vào `supportedLanguages`, `FALLBACK_LANGUAGE = 'vi'`
   - `src/components/setting/setting-verge-basic.tsx` → nhãn `vi: 'Tiếng Việt'`
   - `crates/clash-verge-i18n/src/lib.rs` → `DEFAULT_LANGUAGE = "vi"`, fallback `"vi"`
   - `crates/clash-verge-i18n/locales/vi.yml` → file dịch phía Rust
   - `src-tauri/src/core/updater.rs` → NSIS LANGID `vi → 1066`
   - `src-tauri/tauri.conf.json` → `createUpdaterArtifacts: false` (build local không cần khoá ký)

## Cách dùng

```powershell
# Áp patch lên source hiện tại
python E:\ClashVerge-vn\vi-patch\apply_vi_patch.py --repo E:\ClashVerge-vn

# Chỉ kiểm tra (không ghi file)
python E:\ClashVerge-vn\vi-patch\apply_vi_patch.py --repo E:\ClashVerge-vn --check
```

Hoặc dùng script cập nhật đầy đủ ở thư mục cha:

```powershell
E:\ClashVerge-vn\update-vi.ps1            # tự lấy bản mới nhất, build, cài
E:\ClashVerge-vn\update-vi.ps1 -Autofill  # key mới chưa dịch -> tạm dùng tiếng Anh
E:\ClashVerge-vn\update-vi.ps1 -Check     # chỉ kiểm tra có bản mới
```

## Khi upstream thêm chuỗi mới

Script in danh sách key thiếu, ví dụ:

```
[coverage] settings.json: thiếu 3 key -> auto.disable, auto.enable, auto.hint
```

- Chạy `--autofill` để app vẫn chạy được (các key mới hiển thị tiếng Anh).
- Sau đó dịch tay các key đó trong `vi-patch/src/locales/vi/<file>.json`,
  rồi chạy lại script (không cần `--autofill`).

## Lưu ý

- `%APPDATA%\io.github.clash-verge-rev.clash-verge-rev\` (profiles, verge.yaml) **không** bị
  bộ cài ghi đè, nên lựa chọn `language: vi` vẫn được giữ qua các lần cập nhật.
- Cái mất khi cập nhật bản chính thức là **file dịch nằm trong exe** → phải build lại bằng script này.
