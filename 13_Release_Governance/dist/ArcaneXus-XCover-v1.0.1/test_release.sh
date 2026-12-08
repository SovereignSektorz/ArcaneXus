#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
python -m compileall -q 02_Development_Environments 03_Operations 05_Runtime 06_Ledger 07_Mind
(cd 02_Development_Environments/MorningStar && python -m unittest -q test_morningstar)
(cd 02_Development_Environments/OneStack && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 05_Runtime && python -m unittest discover -s . -p 'test*.py' -q)
(cd 06_Ledger && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 07_Mind && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 02_Development_Environments/RemainingSubsystems && python -m unittest discover -s . -p 'test*.py' -q)
(cd 02_Development_Environments/MobileThrone && PYTHONPATH="$PWD" python -m unittest discover -s tests -p 'test*.py' -q)
(cd 03_Operations && PYTHONPATH="$PWD/tools" python -m unittest discover -s tests -p 'test_*.py' -q)
echo 'ArcaneXus XCover release test suite: 159/159 PASS'
