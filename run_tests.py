"""Keep diagnostics useful without disclosing traces, command output or fixtures."""

import sys
import unittest
from pathlib import Path


class Report(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.subtests = 0

    def addSubTest(self, test, subtest, err):
        self.subtests += 1
        super().addSubTest(test, subtest, err)


def run():
    root = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(
        str(root / "tests"), top_level_dir=str(root)
    )
    result = Report()
    suite.run(result)
    if result.testsRun and result.wasSuccessful():
        print(
            f"OK · {result.testsRun} testes e {result.subtests} subtestes passaram. Confira os fluxos em ./private.sh --help."
        )
        return 0
    failed = sorted(
        {test.id().split(" ")[0] for test, _ in result.errors + result.failures}
    )
    print(
        f"ERRO · {len(result.errors)} erros e {len(result.failures)} falhas em {result.testsRun} testes. Revise os casos indicados e execute ./test.sh novamente.",
        *failed,
        sep="\n",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (Exception, KeyboardInterrupt):
        sys.exit(
            "ERRO · Testes interrompidos. Confira Python 3.10+, a pasta tests e execute ./test.sh novamente."
        )
