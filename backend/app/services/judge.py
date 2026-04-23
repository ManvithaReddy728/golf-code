from __future__ import annotations

import os
import tempfile
import time
from dataclasses import dataclass

import docker
from docker.errors import DockerException

from app.core.config import settings
from app.models import Language


@dataclass
class ExecResult:
    passed: bool
    stdout: str
    stderr: str
    exit_code: int
    time_ms: int


def _normalize_out(s: str) -> str:
    # Prototype rule: ignore trailing whitespace/newlines differences
    return "\n".join([line.rstrip() for line in s.strip().splitlines()]).strip()


def _image_for(lang: Language) -> str:
    if lang == Language.python:
        return "codegolf-python:latest"
    if lang == Language.javascript:
        return "codegolf-node:latest"
    if lang == Language.c:
        return "codegolf-c:latest"
    raise ValueError("Unsupported language")


def _cmd_for(lang: Language) -> list[str]:
    if lang == Language.python:
        return ["python", "/work/main.py"]
    if lang == Language.javascript:
        return ["node", "/work/main.js"]
    if lang == Language.c:
        # image compiles /work/main.c into /work/a.out at runtime
        return ["/bin/sh", "-lc", "gcc -O2 -std=c11 /work/main.c -o /work/a.out && /work/a.out"]
    raise ValueError("Unsupported language")


def run_in_sandbox(lang: Language, source_code: str, stdin_data: str) -> tuple[str, str, int, int]:
    """
    Returns (stdout, stderr, exit_code, time_ms).
    """
    if not settings.docker_enabled:
        raise RuntimeError("Docker sandbox disabled by config")

    try:
        client = docker.from_env()
    except DockerException as e:
        raise RuntimeError(f"Docker not available: {e}") from e

    with tempfile.TemporaryDirectory(prefix="codegolf_") as tmp:
        filename = {"python": "main.py", "javascript": "main.js", "c": "main.c"}[lang.value]
        src_path = os.path.join(tmp, filename)
        with open(src_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(source_code)

        start = time.time()
        container = None
        try:
            container = client.containers.create(
                image=_image_for(lang),
                command=_cmd_for(lang),
                network_disabled=True,
                mem_limit=settings.docker_memory,
                nano_cpus=int(settings.docker_cpus * 1_000_000_000),
                pids_limit=128,
                stdin_open=True,
                tty=False,
                detach=True,
                volumes={tmp: {"bind": "/work", "mode": "ro"}},
                working_dir="/work",
            )
            container.start()

            if stdin_data:
                try:
                    sock = container.attach_socket(params={"stdin": 1, "stream": 1, "stdout": 0, "stderr": 0})
                    try:
                        sock._sock.sendall(stdin_data.encode("utf-8"))
                        sock._sock.shutdown(1)
                    finally:
                        sock.close()
                except Exception:
                    # if stdin attach fails, proceed; program may still run
                    pass

            res = container.wait(timeout=settings.docker_timeout_seconds)
            exit_code = int(res.get("StatusCode", 1))
            stdout = (container.logs(stdout=True, stderr=False) or b"").decode("utf-8", errors="replace")
            stderr = (container.logs(stdout=False, stderr=True) or b"").decode("utf-8", errors="replace")
            elapsed_ms = int((time.time() - start) * 1000)
            return stdout, stderr, exit_code, elapsed_ms
        except Exception as e:
            # try to kill on timeout/other errors
            if container is not None:
                try:
                    container.kill()
                except Exception:
                    pass
            elapsed_ms = int((time.time() - start) * 1000)
            return "", f"{type(e).__name__}: {e}", 124, elapsed_ms
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:
                    pass


def judge_io(
    lang: Language,
    source_code: str,
    tests: list[tuple[str, str]],
) -> tuple[bool, list[ExecResult], str]:
    """
    Returns: (accepted, per_test_results, final_status)
    final_status in: accepted, wrong_answer, runtime_error, time_limit, compile_error
    """
    results: list[ExecResult] = []
    accepted = True
    final_status = "accepted"

    for inp, expected in tests:
        out, err, code, tms = run_in_sandbox(lang, source_code, inp)
        passed = (code == 0) and (_normalize_out(out) == _normalize_out(expected))

        if code == 124:
            accepted = False
            final_status = "time_limit"
        elif code != 0:
            accepted = False
            # For C, compile errors surface as nonzero exit; treat as compile_error if gcc output present
            if lang == Language.c and ("error:" in err.lower() or "gcc" in err.lower()):
                final_status = "compile_error"
            else:
                final_status = "runtime_error"
        elif not passed:
            accepted = False
            final_status = "wrong_answer"

        results.append(
            ExecResult(passed=passed, stdout=out, stderr=err, exit_code=code, time_ms=tms)
        )
        if not accepted:
            break

    return accepted, results, final_status

