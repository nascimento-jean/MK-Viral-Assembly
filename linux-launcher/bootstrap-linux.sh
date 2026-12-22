#!/usr/bin/env bash
set -euo pipefail

REPOSITORY="${MKVA_REPOSITORY:-https://github.com/nascimento-jean/MK-Viral-Assembly}"
RELEASE_REF="${MKVA_RELEASE_REF:-v1.2.5}"
RELEASE_REVISION="${MKVA_RELEASE_REVISION:-bundled-references-2026-12-22}"
APP_DATA_DIR="${MKVA_APP_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/mk-viral-assembly}"
INSTALL_DIR="${MKVA_INSTALL_DIR:-$APP_DATA_DIR/source}"
MINIFORGE_DIR="${MKVA_CONDA_DIR:-$APP_DATA_DIR/miniforge3}"
NEXTFLOW_ENV="$APP_DATA_DIR/envs/nextflow"
WEBTOOL_ENV="$APP_DATA_DIR/envs/mkva-webtool"
WORK_DIR="$(mktemp -d -t mkva-linux-install-XXXXXX)"
NF_TEST_VERSION="${MKVA_NF_TEST_VERSION:-0.9.5}"

cleanup() {
  case "$WORK_DIR" in
    "${TMPDIR:-/tmp}"/mkva-linux-install-*) rm -rf -- "$WORK_DIR" ;;
    *) printf 'Refusing to remove unexpected temporary path: %s\n' "$WORK_DIR" >&2 ;;
  esac
}
trap cleanup EXIT
status() { printf 'STATUS:%s\n' "$1"; }
fail() { printf 'ERROR:%s\n' "$1" >&2; exit 1; }

if [[ "${MKVA_BOOTSTRAP_TEST:-}" == "1" ]]; then
  command -v bash >/dev/null
  command -v python3 >/dev/null
  command -v tar >/dev/null
  [[ "$(uname -m)" == "x86_64" ]] || fail "This package currently supports x86-64 systems only."
  printf 'MKVA_TARGET=%s\n' "$INSTALL_DIR"
  printf 'MKVA_RELEASE=%s\n' "$RELEASE_REF"
  exit 0
fi

[[ "$(uname -m)" == "x86_64" ]] || fail "This installer currently supports Ubuntu x86-64 only."
command -v python3 >/dev/null || fail "Python 3 is required."
command -v tar >/dev/null || fail "The tar utility is required."
mkdir -p "$APP_DATA_DIR" "$APP_DATA_DIR/envs"

MARKER="$INSTALL_DIR/.mkva-managed-install"
INSTALLED_RELEASE=""
INSTALLED_REVISION=""
if [[ -f "$MARKER" ]]; then
  INSTALLED_RELEASE="$(sed -n 's/^release=//p' "$MARKER" | head -n 1)"
  INSTALLED_REVISION="$(sed -n 's/^revision=//p' "$MARKER" | head -n 1)"
fi

NEEDS_SOURCE=0
if [[ ! -f "$INSTALL_DIR/main.nf" || ! -x "$INSTALL_DIR/webtool/start-local.sh" ]]; then
  if [[ -e "$INSTALL_DIR" && ! -f "$MARKER" ]]; then
    fail "$INSTALL_DIR exists but is not a complete managed installation. Rename it and open the application again."
  fi
  NEEDS_SOURCE=1
elif [[ "$INSTALLED_RELEASE" != "$RELEASE_REF" || "$INSTALLED_REVISION" != "$RELEASE_REVISION" ]]; then
  NEEDS_SOURCE=1
fi

if [[ "$NEEDS_SOURCE" == "1" ]]; then
  status "Downloading MK-Viral-Assembly ${RELEASE_REF}..."
  archive="$WORK_DIR/mkva.tar.gz"
  if [[ "$RELEASE_REF" == v* ]]; then
    download_url="${REPOSITORY}/archive/refs/tags/${RELEASE_REF}.tar.gz"
  else
    download_url="${REPOSITORY}/archive/refs/heads/${RELEASE_REF}.tar.gz"
  fi
  python3 - "$download_url" "$archive" <<'PY'
import pathlib
import sys
import urllib.request

url, target = sys.argv[1:]
request = urllib.request.Request(url, headers={"User-Agent": "MK-Viral-Assembly-Ubuntu-Installer"})
with urllib.request.urlopen(request, timeout=300) as response, pathlib.Path(target).open("wb") as output:
    while block := response.read(1024 * 1024):
        output.write(block)
PY
  mkdir -p "$WORK_DIR/source"
  tar -xzf "$archive" -C "$WORK_DIR/source" --strip-components=1
  [[ -f "$WORK_DIR/source/main.nf" ]] || fail "The downloaded release is not a valid MK-Viral-Assembly package."
  chmod +x "$WORK_DIR/source/webtool/start-local.sh" "$WORK_DIR/source/webtool/stop-local.py" "$WORK_DIR/source/webtool/verify-install.sh"
  if [[ -e "$INSTALL_DIR" ]]; then
    status "Updating the managed MK-Viral-Assembly installation..."
    cp -a "$WORK_DIR/source/." "$INSTALL_DIR/"
  else
    mv "$WORK_DIR/source" "$INSTALL_DIR"
  fi
fi

if [[ "${MKVA_BOOTSTRAP_SOURCE_TEST:-}" == "1" ]]; then
  printf 'MKVA_TARGET=%s\n' "$INSTALL_DIR"
  exit 0
fi

if [[ ! -x "$MINIFORGE_DIR/bin/conda" ]]; then
  status "Installing the isolated package manager..."
  installer="$WORK_DIR/miniforge.sh"
  python3 - "$installer" <<'PY'
import pathlib
import sys
import urllib.request

url = "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh"
request = urllib.request.Request(url, headers={"User-Agent": "MK-Viral-Assembly-Ubuntu-Installer"})
with urllib.request.urlopen(request, timeout=300) as response, pathlib.Path(sys.argv[1]).open("wb") as output:
    while block := response.read(1024 * 1024):
        output.write(block)
PY
  bash "$installer" -b -p "$MINIFORGE_DIR"
fi

CONDA_EXE="$MINIFORGE_DIR/bin/conda"
status "Installing Nextflow and Java..."
if [[ ! -x "$NEXTFLOW_ENV/bin/nextflow" || ! -x "$NEXTFLOW_ENV/bin/java" ]]; then
  "$CONDA_EXE" create -y -p "$NEXTFLOW_ENV" -c conda-forge -c bioconda nextflow 'openjdk=17'
fi

NF_TEST_BIN="$INSTALL_DIR/tools/nf-test"
NF_TEST_VERSION_FILE="$INSTALL_DIR/tools/nf-test.version"
INSTALLED_NF_TEST_VERSION="$(cat "$NF_TEST_VERSION_FILE" 2>/dev/null || true)"
if [[ ! -x "$NF_TEST_BIN" || "$INSTALLED_NF_TEST_VERSION" != "$NF_TEST_VERSION" ]]; then
  status "Installing nf-test ${NF_TEST_VERSION} for the WebTool self-test..."
  mkdir -p "$INSTALL_DIR/tools"
  nf_test_installer="$WORK_DIR/install-nf-test.sh"
  nf_test_ready=0
  # Official installer first; some institutional DNS servers do not resolve
  # get.nf-test.com, so fall back to the same release archive on GitHub.
  if python3 - "$nf_test_installer" <<'PY_NF_TEST'
import pathlib
import sys
import urllib.request
request = urllib.request.Request(
    "https://get.nf-test.com",
    headers={"User-Agent": "MK-Viral-Assembly-Ubuntu-Installer"},
)
try:
    with urllib.request.urlopen(request, timeout=300) as response:
        pathlib.Path(sys.argv[1]).write_bytes(response.read())
except Exception as error:
    print(f"get.nf-test.com is unavailable: {error}", file=sys.stderr)
    raise SystemExit(3)
PY_NF_TEST
  then
    if (cd "$INSTALL_DIR/tools" && bash "$nf_test_installer" "$NF_TEST_VERSION"); then
      nf_test_ready=1
    fi
  fi
  if [[ "$nf_test_ready" != "1" || ! -x "$NF_TEST_BIN" ]]; then
    status "Downloading nf-test ${NF_TEST_VERSION} directly from GitHub..."
    python3 - "$NF_TEST_VERSION" "$INSTALL_DIR/tools" <<'PY_NF_TEST_GITHUB' || fail "nf-test could not be downloaded from get.nf-test.com or GitHub."
import io
import pathlib
import sys
import tarfile
import urllib.request
version, tools = sys.argv[1], pathlib.Path(sys.argv[2])
url = f"https://github.com/askimed/nf-test/releases/download/v{version}/nf-test-{version}.tar.gz"
request = urllib.request.Request(url, headers={"User-Agent": "MK-Viral-Assembly-Ubuntu-Installer"})
with urllib.request.urlopen(request, timeout=300) as response:
    archive = response.read()
# Same layout as get.nf-test.com: launcher in tools/, jar in ~/.nf-test/.
targets = {"nf-test": tools / "nf-test", "nf-test.jar": pathlib.Path.home() / ".nf-test" / "nf-test.jar"}
found = set()
with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
    for member in tar.getmembers():
        name = pathlib.PurePosixPath(member.name).name
        if member.isfile() and name in targets:
            targets[name].parent.mkdir(parents=True, exist_ok=True)
            targets[name].write_bytes(tar.extractfile(member).read())
            found.add(name)
missing = set(targets) - found
if missing:
    raise SystemExit("nf-test archive is missing: " + ", ".join(sorted(missing)))
targets["nf-test"].chmod(0o755)
PY_NF_TEST_GITHUB
  fi
  [[ -x "$NF_TEST_BIN" ]] || fail "nf-test installation did not produce the expected executable."
  printf '%s\n' "$NF_TEST_VERSION" > "$NF_TEST_VERSION_FILE"
fi

status "Installing the WebTool runtime..."
if [[ ! -x "$WEBTOOL_ENV/bin/npm" || ! -x "$WEBTOOL_ENV/bin/node" ]]; then
  "$CONDA_EXE" create -y -p "$WEBTOOL_ENV" -c conda-forge 'nodejs=22'
fi

status "Preparing the graphical interface..."
(
  cd "$INSTALL_DIR/webtool"
  PATH="$WEBTOOL_ENV/bin:$PATH" "$WEBTOOL_ENV/bin/npm" ci --no-audit --no-fund
  PATH="$WEBTOOL_ENV/bin:$PATH" "$WEBTOOL_ENV/bin/npm" run build
)

status "Validating the installation..."
MKVA_NEXTFLOW="$NEXTFLOW_ENV/bin/nextflow" \
MKVA_JAVA="$NEXTFLOW_ENV/bin/java" \
MKVA_NF_TEST="$NF_TEST_BIN" \
MKVA_NODE_ENV_BIN="$WEBTOOL_ENV/bin" \
"$INSTALL_DIR/webtool/verify-install.sh"

cat > "$INSTALL_DIR/.mkva-managed-install" <<EOF
repository=$REPOSITORY
release=$RELEASE_REF
revision=$RELEASE_REVISION
platform=ubuntu
installed_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
EOF

"$CONDA_EXE" clean --all -y >/dev/null 2>&1 || true
PATH="$WEBTOOL_ENV/bin:$PATH" "$WEBTOOL_ENV/bin/npm" cache clean --force >/dev/null 2>&1 || true
printf 'MKVA_TARGET=%s\n' "$INSTALL_DIR"
status "Installation completed."
