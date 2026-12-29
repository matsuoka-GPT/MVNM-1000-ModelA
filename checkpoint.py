"""Validation of single-member gzip checkpoints. Never rewrite the state."""
import hashlib
import json
import zlib

EXACT = "PASS — Exact Match"
CONTENT = "PASS — Content Match"
MISMATCH = "FAIL — Content Mismatch"
INVALID = "FAIL — Invalid Checkpoint"


class CheckpointError(ValueError):
    pass


def check(path, compressed_sha, content_sha, size):
    try:
        data = path.read_bytes()
        wrapper = hashlib.sha256(data).hexdigest()
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
        raw = decoder.decompress(data)
        if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError("truncated stream or extra bytes")
        digest = hashlib.sha256(raw).hexdigest()
        state = json.loads(raw)
        validation = state["engine"]["validation"]
        if not isinstance(validation, dict) or not validation:
            raise ValueError("missing validation table")
    except (OSError, zlib.error, ValueError, TypeError, KeyError, RecursionError) as exc:
        raise CheckpointError(f"{INVALID}: {path}: {exc}") from exc
    if digest != content_sha or len(raw) != size:
        raise CheckpointError(f"{MISMATCH}: {path}: expected={content_sha} actual={digest}")
    status = EXACT if wrapper == compressed_sha else CONTENT
    return status, wrapper, digest, validation
