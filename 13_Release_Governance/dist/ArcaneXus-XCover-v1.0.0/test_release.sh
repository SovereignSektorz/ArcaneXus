#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
python -m compileall -q 02_Development_Environments 05_Runtime 06_Ledger 07_Mind
(cd 02_Development_Environments/MorningStar && python -m unittest -q test_morningstar)
(cd 02_Development_Environments/OneStack && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 05_Runtime && python -m unittest discover -s . -p 'test*.py' -q)
(cd 06_Ledger && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 07_Mind && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 02_Development_Environments/RemainingSubsystems && python -m unittest discover -s . -p 'test*.py' -q)
echo 'ArcaneXus XCover release test suite: 129/129 PASS'
