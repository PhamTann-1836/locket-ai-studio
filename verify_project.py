"""Offline validation for the Locket AI backend assets and Photobooth presets."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys

from PIL import Image
from backend_py.composition import compose_images, validate_composition_request

ROOT = Path(__file__).resolve().parent
ASSET_ROOT = ROOT / "assets" / "filters"
MANIFEST = ASSET_ROOT / "render-presets.json"


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    presets = manifest.get("presets", {})
    assets = sorted({entry["asset"].split("/")[-1] for entry in presets.values()})
    missing = [name for name in assets if not (ASSET_ROOT / name).is_file()]

    print(f"Preset: {len(presets)}")
    print(f"Anh asset duy nhat: {len(assets)}")
    print(f"Anh con thieu: {len(missing)}")
    for name in missing:
        print(f"  THIEU: {name}")

    source = Image.new("RGB", (320, 240), (180, 120, 90))
    buffer = io.BytesIO()
    source.save(buffer, format="JPEG")
    source.close()
    source_bytes = buffer.getvalue()

    passed, failed, skipped = [], [], []
    for preset_id, entry in presets.items():
        if not (ASSET_ROOT / entry["asset"].split("/")[-1]).is_file():
            skipped.append(preset_id)
            continue
        count = 4 if entry["kind"] == "photobooth" else 1
        try:
            validate_composition_request(preset_id, count, manifest_path=MANIFEST, asset_root=ASSET_ROOT)
            output, mime, metadata = compose_images(
                [(source_bytes, "image/jpeg")] * count,
                preset_id,
                manifest_path=MANIFEST,
                asset_root=ASSET_ROOT,
            )
            if mime != "image/png" or not output.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Dau ra khong phai PNG")
            with Image.open(io.BytesIO(output)) as result:
                result.verify()
            passed.append(preset_id)
        except Exception as exc:  # print only the local validation failure
            failed.append((preset_id, str(exc)))

    print(f"Preset kiem tra thanh cong: {len(passed)}")
    print(f"Preset bo qua do thieu anh: {len(skipped)}")
    print(f"Preset loi: {len(failed)}")
    for preset_id, error in failed:
        print(f"  LOI {preset_id}: {error}")

    if missing or failed:
        return 1
    print("OK: tat ca preset va anh deu hop le.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
