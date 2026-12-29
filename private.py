import sys


def start():
    if sys.version_info < (3, 10):
        sys.exit(
            "ERRO · Python antigo. Instale Python 3.10 ou superior e execute novamente."
        )
    try:
        from private_cli.cli import main
    except (ImportError, SyntaxError):
        sys.exit(
            "ERRO · CLI incompleto. Restaure a pasta private_cli e execute ./test.sh."
        )
    return main()


if __name__ == "__main__":
    sys.exit(start())
