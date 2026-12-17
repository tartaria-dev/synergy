# SPDX-License-Identifier: GPL-3.0-only

### imports

import subprocess
import sys
import textwrap

from .constants import CMD_SPAWN, CSHELL_IS_DISABLED, IN_CSHELL_ENV

### host command execution logic


def cmd_sys_exec(args: list[str]) -> None:
    if not IN_CSHELL_ENV:
        print("[!!!] This cannot be run outside of your container shell.")
        sys.exit(1)

    if args:
        cmd = ["env", "CSHELL_BYPASS=1", "bash", "-lic", " ".join(args)]
    else:
        prefix = "\033[36m[host] \033[0m"
        cmd = ["env", f"SHELL_PROMPT_PREFIX={prefix}", "fish", "-l"]
        print()  # we LOVE making output look good (we LOVE casting spells)

    raise SystemExit(subprocess.run(["host-spawn", *cmd], check=False).returncode)


### devmode logic


def cmd_sys_devmode() -> None:
    print(
        textwrap.dedent("""\
        [-i-] Enabling developer mode for this boot.
        [-i-] A writable overlay will be mounted over /usr and CShell services will be stopped.
        [-i-] Press Enter to proceed, or CTRL+C to abort.
        """)
    )

    try:
        input()
    except (KeyboardInterrupt, EOFError):
        print("[-i-] Aborting.")
        sys.exit(0)

    print("[1/2] Mounting overlay over /usr.")
    print("[-i-] Please authenticate when prompted.")

    try:
        subprocess.run([*CMD_SPAWN, "pkexec", "bootc", "usr-overlay"], check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to mount overlay over /usr: {err}")
        sys.exit(1)

    print("\n[2/2] Stopping CShell services.")
    print("[-i-] Please authenticate when prompted.")

    try:
        subprocess.run(
            [*CMD_SPAWN, "pkexec", "systemctl", "stop", "cshell-filesystemd"],
            check=True,
        )
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to stop system CShell service: {err}")
        sys.exit(1)

    if not CSHELL_IS_DISABLED:
        try:
            subprocess.run(
                [*CMD_SPAWN, "systemctl", "--user", "stop", "cshell-containerd"],
                check=True,
            )
        except (subprocess.SubprocessError, OSError) as err:
            print(f"[!!!] Failed to stop user CShell service: {err}")
            sys.exit(1)

    print(
        textwrap.dedent("""\
        \n[-i-] Developer mode enabled.
        [-i-] To exit developer mode, reboot or shut down.
        """)
    )
