# SPDX-License-Identifier: GPL-3.0-only

### imports

import subprocess
import sys
import textwrap
from pathlib import Path

from .constants import CMD_SPAWN, CSHELL_IS_DISABLED

### CShell restart/disable/enable logic


def cmd_restart_ctr() -> None:
    if CSHELL_IS_DISABLED:
        print("[!!!] Cannot restart your container shell if it is disabled.")
        print("[!!!] Enable it with 'synergy enable-ctr'.")
        sys.exit(1)

    print(
        textwrap.dedent("""\
        [-i-] Restarting your container shell.
        [-i-] Any active processes in this container will be terminated.
        [-i-] Press Enter to proceed, or CTRL+C to abort.
        """)
    )

    try:
        input()
    except (KeyboardInterrupt, EOFError):
        print("[-i-] Aborting.")
        sys.exit(0)

    try:
        (Path.home() / ".cache").mkdir(parents=True, exist_ok=True)
        (Path.home() / ".cache/cshell-restart").touch()
    except OSError as err:
        print(f"[!!!] Failed to create marker file: {err}")
        sys.exit(1)

    try:
        subprocess.run(
            [
                *CMD_SPAWN,
                "systemctl",
                "--user",
                "restart",
                "--no-block",
                "cshell-containerd",
            ],
            check=True,
        )
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to restart container: {err}")
        sys.exit(1)


def cmd_disable_ctr() -> None:
    if CSHELL_IS_DISABLED:
        print("[!!!] Your container shell is already disabled.")
        sys.exit(1)

    print(
        textwrap.dedent("""\
        [-i-] Disabling container shell.
        [-i-] This will disable autostart for your container and make bash the default shell.
        [-i-] Press Enter to proceed, or CTRL+C to abort.
        """)
    )

    try:
        input()
    except (KeyboardInterrupt, EOFError):
        print("[-i-] Aborting.")
        sys.exit(0)

    try:
        (Path.home() / ".config/cshell").mkdir(parents=True, exist_ok=True)
        (Path.home() / ".config/cshell/disable").touch()
    except OSError as err:
        print(f"[!!!] Failed to create marker file: {err}")
        sys.exit(1)

    print(
        textwrap.dedent("""\
        [-i-] Your container shell has been disabled, log out and back in to apply changes.
        [-i-] Run 'synergy enable-ctr' inside your host shell to enable it.
        [-i-] You'll then need to log out then back in again.
        """)
    )


def cmd_enable_ctr() -> None:
    if not CSHELL_IS_DISABLED:
        print("[!!!] Your container shell is already enabled.")
        sys.exit(1)

    print(
        textwrap.dedent("""\
        [-i-] Enabling container shell.
        [-i-] This will enable autostart for your container and make it your default shell again.
        [-i-] Press Enter to proceed, or CTRL+C to abort.
        """)
    )

    try:
        input()
    except (KeyboardInterrupt, EOFError):
        print("[-i-] Aborting.")
        sys.exit(0)

    try:
        subprocess.run(["rm", "-f", Path.home() / ".config/cshell/disable"], check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to remove marker file: {err}")
        sys.exit(1)

    print(
        textwrap.dedent("""\
        [-i-] Your container shell has been enabled, log out and back in to apply changes.
        [-i-] Run 'synergy disable-ctr' inside your container shell to disable it.
        [-i-] You'll then need to log out then back in again.
        """)
    )
