---
name: mode-switch
description: Switch the project opencode.json provider between Docker mode (local proxy) and host mode (default OpenRouter). Use when the user says "switch to docker mode", "switch to host mode", "mode docker", "mode host", "change mode to docker", "change mode to host", "docker mode", "host mode", or similar.
---

# Mode Switch — Docker ↔ Host

## Steps

1. Read `/workspace/opencode.json`
2. Determine intent from user: `docker` or `host`
3. If **docker**: replace `"provider": {`... block with the Docker proxy config below
4. If **host**: replace the Docker proxy block with `"provider": {}`
5. Preserve all other fields untouched
6. Write the file back
7. Read and confirm only `provider` field changed
8. Tell user: *"Done. Restart opencode for the change to take effect."*

### Docker provider block
```json
"provider": {
  "openrouter": {
    "options": { "baseURL": "http://127.0.0.1:8787/v1" },
    "models": {
      "deepseek/deepseek-v4-flash": {
        "id": "openrouter/deepseek/deepseek-v4-flash",
        "name": "DeepSeek V4 Flash"
      }
    }
  }
}
```

### Host provider block
```json
"provider": {}
```