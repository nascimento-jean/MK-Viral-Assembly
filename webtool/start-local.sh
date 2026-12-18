#!/usr/bin/env bash
set -euo pipefail

WEBTOOL_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$WEBTOOL_DIR")"
MARKER="$PROJECT_DIR/.mkva-managed-install"

# Versão mínima exigida por webtool/package.json ("engines.node").
MIN_NODE_VERSION="22.13.0"

# Retorna 0 quando o executável node informado atende à versão mínima.
node_is_compatible() {
  local version
  version="$("$1" --version 2>/dev/null)" || return 1
  version="${version#v}"
  [[ "$(printf '%s\n%s\n' "$MIN_NODE_VERSION" "$version" | sort -V | head -n 1)" == "$MIN_NODE_VERSION" ]]
}

# Instalações conda candidatas: a registrada pelo instalador e as do usuário
# atual e do dono do projeto.
bases=()
marker_base="$(sed -n 's/^conda_base=//p' "$MARKER" 2>/dev/null | head -n 1 || true)"
[[ -n "$marker_base" ]] && bases+=("$marker_base")

project_owner="$(stat -c %U "$PROJECT_DIR" 2>/dev/null || true)"
project_home=""
if [[ -n "$project_owner" ]] && command -v getent >/dev/null 2>&1; then
  project_home="$(getent passwd "$project_owner" | cut -d: -f6)"
fi
for home_dir in "$HOME" "$project_home"; do
  [[ -n "$home_dir" ]] || continue
  bases+=("$home_dir/miniforge3" "$home_dir/miniconda3" "$home_dir/anaconda3" "$home_dir/mambaforge")
done

# Ordem de busca do Node.js: MKVA_NODE_ENV_BIN > ambiente conda mkva-webtool >
# Node.js e npm instalados globalmente (PATH), se a versão for compatível.
if [[ -z "${MKVA_NODE_ENV_BIN:-}" ]]; then
  for base in "${bases[@]}"; do
    if [[ -x "$base/envs/mkva-webtool/bin/node" && -x "$base/envs/mkva-webtool/bin/npm" ]]; then
      MKVA_NODE_ENV_BIN="$base/envs/mkva-webtool/bin"
      break
    fi
  done
fi
if [[ -z "${MKVA_NODE_ENV_BIN:-}" ]]; then
  global_node="$(command -v node 2>/dev/null || true)"
  if [[ -n "$global_node" ]]; then
    global_bin="$(dirname "$global_node")"
    if [[ ! -x "$global_bin/npm" ]]; then
      echo "Node.js global encontrado em $global_node, mas o npm não está na mesma pasta." >&2
    elif ! node_is_compatible "$global_node"; then
      echo "Node.js global $("$global_node" --version 2>/dev/null) em $global_node é anterior à versão mínima $MIN_NODE_VERSION." >&2
    else
      MKVA_NODE_ENV_BIN="$global_bin"
    fi
  fi
fi
NODE_ENV_BIN="${MKVA_NODE_ENV_BIN:-}"

if [[ -z "$NODE_ENV_BIN" || ! -x "$NODE_ENV_BIN/node" || ! -x "$NODE_ENV_BIN/npm" ]]; then
  echo "Node.js da webtool não encontrado para o usuário $(id -un)." >&2
  echo "Reabra o instalador para reparar automaticamente o ambiente," >&2
  echo "ou instale o Node.js $MIN_NODE_VERSION ou mais recente (com npm) no PATH." >&2
  exit 21
fi

cd "$WEBTOOL_DIR"

# Instalação conda que contém o ambiente nextflow: a do Node.js, quando ele vem
# do ambiente mkva-webtool; caso contrário, a primeira candidata que o possua.
CONDA_BASE=""
case "$NODE_ENV_BIN" in
  */envs/mkva-webtool/bin) CONDA_BASE="${NODE_ENV_BIN%/envs/mkva-webtool/bin}" ;;
esac
if [[ -z "$CONDA_BASE" ]]; then
  for base in "${bases[@]}"; do
    if [[ -x "$base/envs/nextflow/bin/nextflow" ]]; then
      CONDA_BASE="$base"
      break
    fi
  done
fi

export PATH="$NODE_ENV_BIN${CONDA_BASE:+:$CONDA_BASE/bin}:$PATH"
if [[ -z "${MKVA_NEXTFLOW:-}" && -n "$CONDA_BASE" && -x "$CONDA_BASE/envs/nextflow/bin/nextflow" ]]; then
  export MKVA_NEXTFLOW="$CONDA_BASE/envs/nextflow/bin/nextflow"
fi
if [[ -z "${MKVA_JAVA:-}" && -n "$CONDA_BASE" && -x "$CONDA_BASE/envs/nextflow/bin/java" ]]; then
  export MKVA_JAVA="$CONDA_BASE/envs/nextflow/bin/java"
fi
if [[ -z "${MKVA_NEXTFLOW:-}" ]] && command -v nextflow >/dev/null 2>&1; then
  export MKVA_NEXTFLOW="$(command -v nextflow)"
fi
if [[ -z "${MKVA_NF_TEST:-}" && -x "$PROJECT_DIR/tools/nf-test" ]]; then
  export MKVA_NF_TEST="$PROJECT_DIR/tools/nf-test"
fi
if [[ -z "${MKVA_NEXTFLOW:-}" || ! -x "$MKVA_NEXTFLOW" ]]; then
  echo "Nextflow não encontrado no ambiente gerenciado (${CONDA_BASE:-nenhuma instalação conda localizada}) nem no PATH." >&2
  echo "Reabra o instalador para reparar automaticamente o ambiente." >&2
  exit 22
fi

http_ok() {
  python3 - "$1" <<'PY'
import sys
from urllib.request import ProxyHandler, build_opener

try:
    opener = build_opener(ProxyHandler({}))
    with opener.open(sys.argv[1], timeout=1) as response:
        raise SystemExit(0 if response.status == 200 else 1)
except Exception:
    raise SystemExit(1)
PY
}

cleanup() {
  if [[ -n "${API_PID:-}" ]]; then
    kill "$API_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

API_PID=""
if http_ok "http://127.0.0.1:8787/api/health"; then
  API_WAS_RUNNING=true
else
  python3 local_api.py &
  API_PID=$!
  API_WAS_RUNNING=false
fi

printf '
MK-Viral-Assembly Webtool
'
printf 'Interface: http://localhost:3000
'
printf 'API local: http://localhost:8787/api/health
'

if http_ok "http://127.0.0.1:3000"; then
  printf '
A WebTool já está ativa em http://localhost:3000
'
  printf 'Não foi iniciada uma segunda instância.
'
  if [[ "$API_WAS_RUNNING" == false ]]; then
    printf 'Use Ctrl+C para encerrar a API local.

'
    wait "$API_PID"
  fi
  exit 0
fi

printf 'Use Ctrl+C para encerrar.

'
if [[ -f "$WEBTOOL_DIR/../.mkva-managed-install" && -d "$WEBTOOL_DIR/dist" ]]; then
  PATH="$NODE_ENV_BIN:$PATH" "$NODE_ENV_BIN/npm" run start -- --host 127.0.0.1 --port 3000 --strictPort
else
  PATH="$NODE_ENV_BIN:$PATH" "$NODE_ENV_BIN/npm" run dev
fi