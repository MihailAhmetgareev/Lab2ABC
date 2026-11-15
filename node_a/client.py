from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def send_dataset(data_path: Path, worker_url: str, timeout: float = 120) -> dict:
    address = urlsplit(worker_url)
    if address.scheme not in {"http", "https"} or not address.netloc:
        raise ValueError("Set WORKER_URL or --worker-url to http://<worker-ip>:5051.")
    if not data_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {data_path}")

    # urllib reads the open file in blocks; the client never loads the arrays.
    with data_path.open("rb") as source:
        request = Request(
            worker_url.rstrip("/") + "/process",
            data=source,
            headers={
                "Content-Type": "application/octet-stream",
                "Content-Length": str(os.fstat(source.fileno()).st_size),
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                result = json.load(response)
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            try:
                body = json.loads(body).get("message", body)
            except (ValueError, AttributeError):
                pass
            raise ValueError(f"Worker returned HTTP {exc.code}: {body}") from exc
        except URLError as exc:
            raise ConnectionError(f"Cannot reach worker: {exc.reason}") from exc
    if not isinstance(result, dict) or result.get("status") != "success":
        raise ValueError("Worker did not return a successful processing result.")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path(os.getenv("DATA_PATH", "/home/DATA/digits.npz")))
    parser.add_argument("--worker-url", default=os.getenv("WORKER_URL", ""))
    parser.add_argument("--output", type=Path, default=Path(os.getenv("RESULT_PATH", "/home/RESULTS/result.json")))
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()

    print(f"Sending {args.data} to {args.worker_url}", flush=True)
    result = send_dataset(args.data, args.worker_url, args.timeout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "predictions"}, indent=2))
    print(f"Received {len(result['predictions'])} predictions. Saved to {args.output}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
