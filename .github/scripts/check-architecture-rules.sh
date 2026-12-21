#!/usr/bin/env bash
# Architecture rules CI enforces (ADR-030). Run from the repository root:
#   bash .github/scripts/check-architecture-rules.sh
# Exits non-zero and lists the offending lines when a rule is broken.
set -uo pipefail

failed=0
report() {
  echo "::error::$1"
  echo "$2"
  failed=1
}

# 1. The browser never talks to OpenRouter: the key would be exposed (ADR-005, ADR-030).
hits=$(grep -rniI "openrouter" frontend \
  --exclude-dir=node_modules --exclude-dir=dist --exclude-dir=.angular || true)
[ -n "$hits" ] && report "'openrouter' appears in the front end; AI calls go through the back end only." "$hits"

# 2. Only backend/utils/ai_client.py calls OpenRouter. Settings may name the key
#    (openrouter_api_key), so the check looks for the API address, not the word.
hits=$(grep -rnI "openrouter\.ai" backend \
  --exclude-dir=.venv --exclude-dir=__pycache__ --exclude-dir=fixtures \
  | grep -v "^backend/utils/ai_client\.py:" || true)
[ -n "$hits" ] && report "OpenRouter is called outside backend/utils/ai_client.py." "$hits"

# 3. Services stay free of HTTP: only controllers and dependencies raise HTTPException.
hits=$(grep -rnI "HTTPException" backend --include="*_service.py" --exclude-dir=.venv || true)
[ -n "$hits" ] && report "HTTPException is used in a *_service.py file; raise a plain error and let the controller map it." "$hits"

if [ "$failed" -eq 0 ]; then
  echo "Architecture rules: all passed."
fi
exit "$failed"
