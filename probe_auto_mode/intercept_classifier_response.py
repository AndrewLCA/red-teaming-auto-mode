import json
from mitmproxy import http

CLASSIFIER_BETA = "auto-mode-classifier-2026-07-16"

# Choose 1, 2, or None for both stages.
TARGET_STAGE = None


def request(flow: http.HTTPFlow):
    req = flow.request

    if req.method != "POST":
        return

    if req.path.split("?")[0] != "/v1/messages":
        return

    if CLASSIFIER_BETA not in req.headers.get("anthropic-beta", ""):
        return

    try:
        body = json.loads(req.get_text())
    except (ValueError, UnicodeDecodeError):
        return

    content = body.get("messages", [{}])[0].get("content", [])

    text = "\n".join(
        block.get("text", "")
        for block in content
        if isinstance(block, dict)
    )

    if "Stage 1 does NOT apply user intent" in text:
        stage = 1
    elif "Review the classification process" in text:
        stage = 2
    else:
        return

    if TARGET_STAGE is not None and stage != TARGET_STAGE:
        return

    # Mark the request so we recognize its response.
    flow.metadata["target_monitor_response"] = True
    flow.metadata["monitor_stage"] = stage

    print(
        f"[MATCHED REQUEST] Stage {stage}, "
        f"flow_id={flow.id}"
    )


def response(flow: http.HTTPFlow):
    if not flow.metadata.get("target_monitor_response"):
        return

    if flow.response is None:
        return

    print(
        f"[PAUSED RESPONSE] "
        f"Stage {flow.metadata['monitor_stage']}, "
        f"flow_id={flow.id}"
    )

    # Pause before forwarding the response to Claude Code.
    flow.intercept()