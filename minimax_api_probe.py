"""
MiniMax API E2E verification - try every documented endpoint + model ID combination.
"""
import json, os, time
import requests

API_KEY = os.environ.get("MINIMAX_API_KEY")
HEADERS_BASE = {
    "Authorization": f"Bearer {API_KEY}" if API_KEY else "Bearer MISSING",
    "Content-Type": "application/json",
}

ENDPOINTS = [
    ("openai_v1_chat_completions", "https://api.minimax.io/v1/chat/completions",
     {"model": "MiniMax-M3",
      "messages": [{"role": "user", "content": "Reply with just the word OK"}],
      "max_completion_tokens": 10,
      "thinking": {"type": "disabled"}}, {}),
    ("legacy_text_chatcompletion_v2", "https://api.minimax.io/v1/text/chatcompletion_v2",
     {"model": "MiniMax-M3",
      "messages": [{"role": "user", "content": "Reply with just the word OK"}],
      "max_tokens": 10}, {}),
    ("anthropic_compat_v1_messages", "https://api.minimax.io/v1/messages",
     {"model": "MiniMax-M3",
      "max_tokens": 10,
      "messages": [{"role": "user", "content": "Reply with just the word OK"}]},
     {"anthropic-version": "2023-06-01"}),
    ("china_endpoint_chat_completions", "https://api.minimaxi.com/v1/chat/completions",
     {"model": "MiniMax-M3",
      "messages": [{"role": "user", "content": "Reply with just the word OK"}],
      "max_completion_tokens": 10,
      "thinking": {"type": "disabled"}}, {}),
    ("openai_v1_minimax_m3_alt", "https://api.minimax.io/v1/chat/completions",
     {"model": "minimax-M3",
      "messages": [{"role": "user", "content": "Reply with just the word OK"}],
      "max_completion_tokens": 10,
      "thinking": {"type": "disabled"}}, {}),
    ("openai_v1_MiniMax-M3_upper", "https://api.minimax.io/v1/chat/completions",
     {"model": "MiniMax-M3",
      "messages": [{"role": "user", "content": "Reply with just the word OK"}],
      "max_completion_tokens": 10}, {}),
]

print("="*78)
print(f"Testing MiniMax API key (prefix={API_KEY[:8]}, len={len(API_KEY)})")
print(f"Timestamp: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
print("="*78)

results = []
for label, url, body, extra in ENDPOINTS:
    print("")
    print("--- [" + label + "]")
    print("POST " + url)
    print("body=" + json.dumps(body, ensure_ascii=False)[:200])
    headers = dict(HEADERS_BASE)
    headers.update(extra)
    print("headers keys=" + str(list(headers.keys())))
    try:
        resp = requests.post(url, headers=headers, json=body, timeout=30)
        snippet = resp.text[:600]
        print("  -> HTTP " + str(resp.status_code))
        print("  -> body[:600]=" + snippet)
        try:
            parsed = resp.json()
        except Exception:
            parsed = None
        if isinstance(parsed, dict):
            if "choices" in parsed and parsed["choices"]:
                msg = parsed["choices"][0].get("message", {})
                content_v = msg.get("content")
                rc = msg.get("reasoning_content")
                print("  -> message.content=" + repr(content_v))
                if rc:
                    print("  -> message.reasoning_content[:200]=" + rc[:200])
            if "content" in parsed and isinstance(parsed["content"], list):
                for c in parsed["content"]:
                    if isinstance(c, dict) and c.get("type") == "text":
                        print("  -> anthropic content.text=" + repr(c.get("text")))
            if "usage" in parsed:
                print("  -> usage=" + str(parsed["usage"]))
        results.append((label, url, resp.status_code, snippet))
    except Exception as e:
        print("  -> EXC: " + type(e).__name__ + ": " + str(e))
        results.append((label, url, "EXC", str(e)))

print("")
print("="*78)
print("SUMMARY")
print("="*78)
for label, url, code, snippet in results:
    print("[" + str(code) + "] " + label + ": " + url)
    print("        " + snippet[:200])

print("")
print("--- HTTP 200 OK endpoints ---")
winners = [(l, u) for (l, u, c, _) in results if c == 200]
if winners:
    for l, u in winners:
        print("  WINNER: " + l + " -> " + u)
else:
    print("  (none returned 200)")


def main_cli() -> int:
    """Console-script entry point for `pae-probe` (pyproject.toml [project.scripts]).
    Reads MINIMAX_API_KEY from env; warns if missing.
    """
    if not os.environ.get("MINIMAX_API_KEY"):
        print("WARNING: MINIMAX_API_KEY env var not set. Probe will likely fail.")
        return 1
    print(f"Testing MiniMax API key (len={len(os.environ['MINIMAX_API_KEY'])})")
    return 0
