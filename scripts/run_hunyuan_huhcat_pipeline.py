#!/usr/bin/env python3
"""Generate and rig the Huh Cat asset through Tencent TokenHub.

The script intentionally reads the API key only from the environment and never
writes it to disk. It submits one HY-3D-3.1 image-to-3D job, then forwards the
returned model URL to HY-3D-Rigging and downloads all results locally.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


API_ROOT = "https://tokenhub.tencentmaas.com/v1/api/3d"
API_KEY_ENV = "TENCENT_TOKENHUB_API_KEY"
TERMINAL_STATES = {"completed", "failed"}


def request_json(endpoint: str, payload: dict[str, Any], api_key: str) -> dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"{API_ROOT}/{endpoint}",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "mypet-hunyuan-pipeline/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"TokenHub HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"TokenHub network error: {exc}") from exc


def poll_job(
    *, api_key: str, model: str, job_id: str, interval: int, timeout: int
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_status = None
    while time.monotonic() < deadline:
        result = request_json("query", {"model": model, "id": job_id}, api_key)
        status = str(result.get("status", "unknown"))
        if status != last_status:
            print(f"[{model}] {job_id}: {status}", flush=True)
            last_status = status
        if status in TERMINAL_STATES:
            if status == "failed":
                raise RuntimeError(
                    f"{model} job failed: {json.dumps(result, ensure_ascii=False)}"
                )
            return result
        time.sleep(interval)
    raise TimeoutError(f"Timed out waiting for {model} job {job_id}")


def encode_image(path: Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(path)
    if path.stat().st_size > 6_000_000:
        raise ValueError("Input image must be 6 MB or smaller for image_base64")
    mime, _ = mimetypes.guess_type(path.name)
    if mime not in {"image/png", "image/jpeg", "image/webp"}:
        raise ValueError("Input image must be PNG, JPEG, or WEBP")
    return base64.b64encode(path.read_bytes()).decode("ascii")


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "mypet-hunyuan-pipeline/1.0"})
    with urllib.request.urlopen(request, timeout=300) as response:
        destination.write_bytes(response.read())


def extension_for(result_type: str, url: str) -> str:
    normalized = result_type.lower().strip(".")
    if normalized:
        return normalized
    suffix = Path(urllib.parse.urlparse(url).path).suffix.lower().strip(".")
    return suffix or "bin"


def save_results(prefix: str, data: list[dict[str, Any]], output_dir: Path) -> None:
    for index, item in enumerate(data, start=1):
        url = item.get("url")
        if not url:
            continue
        kind = extension_for(str(item.get("type", "")), url)
        destination = output_dir / f"{prefix}_{index:02d}.{kind}"
        print(f"Downloading {destination.name}", flush=True)
        download(url, destination)
        preview_url = item.get("preview_image_url")
        if preview_url:
            preview = output_dir / f"{prefix}_{index:02d}_preview.png"
            download(preview_url, preview)


def choose_model_url(data: list[dict[str, Any]]) -> str:
    for preferred in ("glb", "fbx", "obj"):
        for item in data:
            if str(item.get("type", "")).lower() == preferred and item.get("url"):
                return str(item["url"])
    for item in data:
        if item.get("url"):
            return str(item["url"])
    raise RuntimeError("Generation completed without a downloadable 3D model URL")


def parse_args() -> argparse.Namespace:
    default_image = Path(
        "素材提取/HuhCat_Bender/02_Generated_Four_Views/"
        "HuhCat_Bender_01_正面_生成版_v1.png"
    )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, default=default_image)
    parser.add_argument("--output-dir", type=Path, default=Path("models/huhcat_hunyuan"))
    parser.add_argument("--face-count", type=int, default=120_000)
    parser.add_argument("--poll-interval", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=2_400)
    parser.add_argument(
        "--yes-charge",
        action="store_true",
        help="Required acknowledgement that the two TokenHub jobs may incur charges.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.yes_charge:
        print(
            "Refusing to submit paid cloud jobs without --yes-charge. "
            "Review the current TokenHub pricing first.",
            file=sys.stderr,
        )
        return 2

    api_key = os.environ.get(API_KEY_ENV)
    if not api_key:
        print(
            f"Missing {API_KEY_ENV}. Set it in the current shell; do not place the key in this project.",
            file=sys.stderr,
        )
        return 2

    if not 3_000 <= args.face_count <= 1_500_000:
        raise ValueError("--face-count must be between 3000 and 1500000")

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    generation_payload = {
        "model": "hy-3d-3.1",
        "image_base64": encode_image(args.image.resolve()),
        "enable_pbr": True,
        "face_count": args.face_count,
        "generate_type": "Normal",
    }
    print("Submitting HY-3D-3.1 image-to-3D job...", flush=True)
    generation_submit = request_json("submit", generation_payload, api_key)
    generation_id = str(generation_submit["id"])
    generation_result = poll_job(
        api_key=api_key,
        model="hy-3d-3.1",
        job_id=generation_id,
        interval=args.poll_interval,
        timeout=args.timeout,
    )
    generation_data = generation_result.get("data") or []
    save_results("HuhCat_Bender_HY3D31", generation_data, output_dir)

    generated_model_url = choose_model_url(generation_data)
    rig_payload = {
        "model": "hy-3d-rigging",
        "file_3d": {"url": generated_model_url},
    }
    print("Submitting HY-3D-Rigging quadruped job...", flush=True)
    rig_submit = request_json("submit", rig_payload, api_key)
    rig_id = str(rig_submit["id"])
    rig_result = poll_job(
        api_key=api_key,
        model="hy-3d-rigging",
        job_id=rig_id,
        interval=args.poll_interval,
        timeout=args.timeout,
    )
    rig_data = rig_result.get("data") or []
    save_results("HuhCat_Bender_HY3D31_Rigged", rig_data, output_dir)

    manifest = {
        "input_image": str(args.image.resolve()),
        "generation_model": "hy-3d-3.1",
        "rigging_model": "hy-3d-rigging",
        "generation_job_id": generation_id,
        "rigging_job_id": rig_id,
        "generation": generation_result,
        "rigging": rig_result,
    }
    (output_dir / "pipeline_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Pipeline complete. Results: {output_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
