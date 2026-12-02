import json, time
from urllib.request import Request, urlopen

def execute(action, config, payload, outputs):
    if action == "noop": return config.get("output", payload)
    if action == "delay": time.sleep(config.get("milliseconds", 0) / 1000); return payload
    if action == "transform":
        value = config.get("value", payload)
        if isinstance(value, str):
            for key, output in outputs.items(): value = value.replace("{{" + key + "}}", json.dumps(output))
        return value if isinstance(value, dict) else {"value": value}
    if action == "http_request":
        body = json.dumps(config.get("json", payload)).encode()
        req = Request(config["url"], data=body, method=config.get("method", "POST"), headers={"Content-Type": "application/json", **config.get("headers", {})})
        with urlopen(req, timeout=config.get("timeout_seconds", 30)) as response: return {"status": response.status, "body": response.read().decode()}
    raise ValueError(f"unsupported action: {action}")
