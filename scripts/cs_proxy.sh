#!/bin/bash
# Start the judge alias proxy once (idempotent). Source cs_env.sh first: needs MODEL_API_KEY in the environment.
# The proxy answers the judge model name the graders ask for with JUDGE_UPSTREAM_MODEL on the free endpoint.
# Judge scores obtained this way are for internal A/B comparison only.
PORT=${PROXY_PORT:-4000}
mkdir -p $HOME/ple/logs
[ -s $HOME/ple/proxy.key ] || (umask 077; head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n' > $HOME/ple/proxy.key)
(
  flock 9
  if ! curl -s -m 5 -o /dev/null "http://127.0.0.1:$PORT/health"; then
    UPSTREAM_BASE_URL=${BASE:-https://integrate.api.nvidia.com/v1} UPSTREAM_API_KEY=$MODEL_API_KEY \
    PROXY_KEY=$(cat $HOME/ple/proxy.key) ALIAS_MODEL=${JUDGE_UPSTREAM_MODEL:-nvidia/nemotron-3-ultra-550b-a55b} \
    PROXY_PORT=$PORT PROXY_LOG=$HOME/ple/logs/judge_proxy.log \
      setsid nohup python3 "$(dirname "${BASH_SOURCE[0]}")/alias_proxy.py" >/dev/null 2>&1 < /dev/null 9>&- &
    sleep 2
  fi
) 9> $HOME/ple/proxy.lock
curl -s -m 5 -o /dev/null "http://127.0.0.1:$PORT/health" && echo "judge proxy up on :$PORT"
