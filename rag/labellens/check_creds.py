#!/usr/bin/env python3
"""Check available API credentials."""
import os

env_path = "/data/profiles/chief/.env"
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                val = val.strip().strip('"').strip("'")
                os.environ[key] = val

# Print relevant env vars
for k in ["OPENAI_API_KEY", "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_BASE_URL"]:
    v = os.environ.get(k, "")
    print(f"{k} = {'set (' + v[:15] + '...)' if v else 'NOT SET'}")

# Try OpenRouter endpoint
print("\nTesting OpenRouter API...")
import requests
headers = {
    "Authorization": f"Bearer {os.environ.get('OPENROUTER_API_KEY', '')}",
    "Content-Type": "application/json",
}
data = {
    "model": "openai/gpt-4o-mini",
    "messages": [{"role": "user", "content": "Say hello"}],
    "max_tokens": 10,
}
try:
    resp = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=15)
    print(f"OpenRouter status: {resp.status_code}")
    if resp.status_code == 200:
        print(f"Response: {resp.json()['choices'][0]['message']['content']}")
    else:
        print(f"Error: {resp.text[:200]}")
except Exception as e:
    print(f"Exception: {e}")

print("\nTesting OpenAI base with OpenRouter key...")
try:
    resp2 = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}", "Content-Type": "application/json"},
        json={"model": "openai/gpt-4o-mini", "messages": [{"role": "user", "content": "Say hi"}], "max_tokens": 10},
        timeout=15
    )
    print(f"OpenAI key on OpenRouter status: {resp2.status_code}")
except Exception as e:
    print(f"Exception: {e}")
