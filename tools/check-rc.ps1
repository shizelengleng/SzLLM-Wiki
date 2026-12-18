param(
    [Parameter(Mandatory)][string]$Archive,
    [string]$Image = 'python:3.11-slim',
    [string]$TestDeps
)
$ErrorActionPreference = 'Stop'
$zip = Get-Item -LiteralPath $Archive
if ($zip.PSIsContainer -or $zip.Extension -ne '.zip') { throw 'Expected a release zip' }
Get-FileHash -LiteralPath $zip.FullName | Format-List Hash
$check = @'
set -eu
python -V
python -m zipfile -e /rc.zip /tmp/wiki
cd /tmp/wiki
python scripts/integrity.py
run_group() {
    python - "$1" <<'PY'
import sys, unittest
name = sys.argv[1]
print(name, flush=True)
suite = unittest.defaultTestLoader.discover("tests", pattern=f"test_{name}.py")
result = unittest.TextTestRunner().run(suite)
sys.exit(0 if result.testsRun > 0 and result.wasSuccessful() and not result.skipped else 1)
PY
}
for name in runtime course_resume build_delivery hub journal; do
    run_group "$name"
done
if [ -d /deps ]; then
    export PYTHONPATH=/deps
    run_group isolation
else
    echo 'SKIP isolation (provide -TestDeps)'
fi
'@
$extra = @()
if ($TestDeps) {
    $deps = Get-Item -LiteralPath $TestDeps
    if (!$deps.PSIsContainer) { throw 'Expected dependency directory' }
    $extra = @('--mount', "type=bind,source=$($deps.FullName),target=/deps,readonly")
}
docker run --rm --network none --user 65534:65534 --read-only --tmpfs /tmp:rw,size=256m -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 --mount "type=bind,source=$($zip.FullName),target=/rc.zip,readonly" @extra $Image sh -c ($check.Replace("`r",""))
if ($LASTEXITCODE -ne 0) { throw 'Container checks failed' }
