# SPDX-License-Identifier: GPL-3.0-only

### imports

import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

from .constants import CMD_SPAWN, CURRENT_SHELL, IN_CSHELL_ENV, TARGET_SHELL

### shell switch logic


def cmd_switch_shell() -> None:
    print(
        textwrap.dedent(f"""\
        \n[-i-] Switching shells from {CURRENT_SHELL} to {TARGET_SHELL}.
        [-i-] Press Enter to proceed, or CTRL+C to abort.
        """)
    )

    try:
        input()
    except (KeyboardInterrupt, EOFError):
        print("[-i-] Aborting.")
        sys.exit(0)

    print("[1/4] Stopping desktop shell.")

    try:
        subprocess.run(
            [*CMD_SPAWN, "systemctl", "--user", "stop", "desktop-shell"], check=True
        )
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to stop desktop shell: {err}")
        subprocess.run(
            [*CMD_SPAWN, "systemctl", "--user", "start", "desktop-shell"], check=False
        )
        sys.exit(1)

    print("\n[2/4] Switching desktop shell.")
    print("[-i-] Please authenticate when prompted.")

    try:
        subprocess.run(
            [*CMD_SPAWN, "sudo", "synergy", "--shell-switcher-internal", TARGET_SHELL],
            check=True,
        )
        subprocess.run([*CMD_SPAWN, "systemctl", "--user", "daemon-reload"], check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to switch desktop shell: {err}")
        subprocess.run(
            [
                *CMD_SPAWN,
                "sudo",
                "synergy",
                "--shell-switcher-internal",
                CURRENT_SHELL,
                "-k",
            ],
            check=True,
        )
        sys.exit(1)

    print("\n[3/4] Applying default dotfiles.")

    try:
        subprocess.run(
            [
                *CMD_SPAWN,
                "chezmoi",
                "apply",
                "--force",
                "--keep-going",
                "-S",
                "/usr/share/tartaria/cherries",
                "--config",
                str(Path.home() / ".config/tartaria/chezmoi/chezmoi.toml"),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        print("[-!-] Some dotfiles failed to get applied.")
    except OSError as err:
        print(f"[-!-] Failed to apply default dotfiles: {err}")
        sys.exit(1)

    print("\n[4/4] Starting desktop shell.")

    try:
        subprocess.run(
            [*CMD_SPAWN, "systemctl", "--user", "start", "desktop-shell"], check=True
        )
        time.sleep(3)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to start desktop shell: {err}")
        subprocess.run(
            [
                *CMD_SPAWN,
                "sudo",
                "synergy",
                "--shell-switcher-internal",
                CURRENT_SHELL,
                "-k",
            ],
            check=True,
        )
        sys.exit(1)

    if (
        subprocess.run(
            [
                *CMD_SPAWN,
                "systemctl",
                "--user",
                "--quiet",
                "is-active",
                "desktop-shell",
            ],
            check=False,
            stdout=subprocess.DEVNULL,
        ).returncode
        != 0
    ):
        print("[!!!] Desktop shell failed to start.")
        subprocess.run(
            [
                *CMD_SPAWN,
                "sudo",
                "synergy",
                "--shell-switcher-internal",
                CURRENT_SHELL,
                "-k",
            ],
            check=True,
        )
        sys.exit(1)

    print("\n[-i-] Desktop switch completed successfully.")
    print("[-i-] Press Enter to exit.")

    try:
        input()
    except (KeyboardInterrupt, EOFError):
        pass


def cmd_switcher(args: list[str]) -> None:
    errexit = True
    target = args[0]

    if (
        os.geteuid() != 0
        or IN_CSHELL_ENV
        or not target
        or target not in ("noctalia", "duxshell")
    ):
        sys.exit(1)

    if "-k" in args:
        errexit = False

    try:
        for sysext in ("noctalia", "duxshell"):
            subprocess.run(
                ["rm", "-f", Path(f"/etc/extensions/{sysext}.raw")], check=True
            )
        subprocess.run(
            [
                "ln",
                "-sT",
                Path(f"/usr/lib/dshellext/sysexts/{target}.raw"),
                Path(f"/etc/extensions/{target}.raw"),
            ],
            check=True,
        )
        subprocess.run(["systemd-sysext", "refresh"], check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to re-link sysexts: {err}")
        if errexit:
            sys.exit(1)

    try:
        subprocess.run("systemd-sysusers", check=True)
        subprocess.run(["systemd-tmpfiles", "--create"], check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to refresh system state: {err}")
        if errexit:
            sys.exit(1)

    try:
        subprocess.run(["systemctl", "daemon-reload"], check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to reload system daemon: {err}")
        if errexit:
            sys.exit(1)

    try:
        subprocess.run(Path("/usr/lib/dshellext/utils/gconf-sync"), check=True)
    except (subprocess.SubprocessError, OSError) as err:
        print(f"[!!!] Failed to sync greeter configs: {err}")
        if errexit:
            sys.exit(1)

    try:
        Path("/etc/dshellext_state").write_text(f"{target}")
    except OSError as err:
        print(f"[!!!] Failed to update sysext state: {err}")
        if errexit:
            sys.exit(1)
