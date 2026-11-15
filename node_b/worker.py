from __future__ import annotations

import os
from shutil import copyfileobj
from tempfile import TemporaryFile

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from processing import process_dataset


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
    random_state = int(os.getenv("RANDOM_STATE", "42"))

    @app.get("/health")
    def health():
        return jsonify(status="ok", role="worker")

    @app.post("/process")
    def process():
        if request.mimetype != "application/octet-stream":
            return jsonify(status="error", message="Send the NPZ file as application/octet-stream."), 415
        if request.content_length is None:
            return jsonify(status="error", message="Content-Length is required."), 411
        try:
            # Each request owns its temporary file and model. No shared dataset on disk.
            with TemporaryFile() as source:
                copyfileobj(request.stream, source, length=64 * 1024)
                source.seek(0)
                result = process_dataset(source, random_state)
            return jsonify(result)
        except ValueError as exc:
            return jsonify(status="error", message=str(exc)), 422

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return jsonify(status="error", message=exc.description), exc.code

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5051, debug=False)
