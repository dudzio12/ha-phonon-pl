"""Home Assistant app entry point: options, model lookup and Wyoming discovery."""

import asyncio
import json
import logging
import os
from pathlib import Path
import socket
import sys
import threading
import time
import urllib.request

LOG = logging.getLogger("start")
PORT = 10220
MODEL_FILES = ("config.json", "tokenizer.json", "model.q8.gguf")


def configure(options: dict) -> None:
    """server.py reads the environment on import, so it has to be set first."""
    for name in ("voice", "threads", "duration", "temperature"):
        if name in options:
            os.environ[name.upper()] = str(options[name])
    os.environ["PORT"] = str(PORT)
    # Voices downloaded on the first start stay in /data, also after updates.
    os.environ["HOME"] = "/data"
    os.environ["HF_HOME"] = "/data/huggingface"


def link_model() -> None:
    """server.py reads /model: the user's own files from /config or the bundled model."""
    for folder in (Path("/config"), Path("/app/model")):
        if all((folder / name).is_file() for name in MODEL_FILES):
            Path("/model").unlink(missing_ok=True)
            Path("/model").symlink_to(folder)
            LOG.info("Model: %s", folder)
            return
    sys.exit(f"Model files not found: {', '.join(MODEL_FILES)}. Copy them from gradium/phonon-40m-pl "
             "to this app's folder in app_configs (see the documentation).")


def announce() -> None:
    """Waits for the port to open and announces the server to the Supervisor."""
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        LOG.info("No Supervisor, skipping discovery")
        return
    while True:
        try:
            socket.create_connection(("127.0.0.1", PORT), 2).close()
            break
        except OSError:
            time.sleep(1)
    data = {"service": "wyoming", "config": {"uri": f"tcp://{socket.gethostname()}:{PORT}"}}
    request = urllib.request.Request(
        os.environ.get("SUPERVISOR_URL", "http://supervisor") + "/discovery", json.dumps(data).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=10).close()
        LOG.info("Announced to Home Assistant: %s", data["config"]["uri"])
    except OSError as e:
        LOG.warning("Discovery failed (%s); add the Wyoming integration manually: %s", e, data["config"]["uri"])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    configure(json.loads(Path("/data/options.json").read_text(encoding="utf-8")))
    link_model()
    import server

    threading.Thread(target=announce, daemon=True).start()
    asyncio.run(server.main())


if __name__ == "__main__":
    main()
