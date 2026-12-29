"""Bound stdout and elapsed time before starting a publication."""

import os
import select
import signal
import subprocess
import time
from contextlib import suppress

from .api import LIMIT, Error, require


def capture(program):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.endswith(("ADMIN_TOKEN", "PUBLISHER_TOKEN"))
        and not (k.startswith("PRIVATE_CLI_") and k.endswith("_APP_TOKEN"))
    }
    try:
        process = subprocess.Popen(
            program,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        raise Error(
            "Programa indisponível. Confira o caminho e a permissão de execução."
        ) from None
    deadline = time.monotonic() + 30
    body = bytearray()
    finished = False
    try:
        while True:
            ready, _, _ = select.select(
                [process.stdout], [], [], max(0, deadline - time.monotonic())
            )
            require(
                ready,
                "Programa excedeu 30 s. Reduza a duração ou publique um arquivo com --file.",
            )
            part = process.stdout.read1(LIMIT + 1 - len(body))
            if not part:
                break
            body.extend(part)
            require(
                len(body) <= LIMIT,
                "Saída extensa. Limite stdout a 16.384 bytes antes de publicar.",
            )
        status = process.wait(timeout=max(0, deadline - time.monotonic()))
        finished = True
        require(
            status == 0,
            "Programa terminou com erro. Confira os argumentos e corrija a execução local antes de publicar.",
        )
        return bytes(body)
    except subprocess.TimeoutExpired:
        raise Error(
            "Programa excedeu 30 s. Reduza a duração ou publique um arquivo com --file."
        ) from None
    finally:
        process.stdout.close()
        if not finished:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
