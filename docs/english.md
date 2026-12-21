# Codex Workspace Kit

A local Python tool for planning, organizing projects, handing work to a new chat, viewing progress and testing backups. No dependencies outside Python 3.10 or later. The interface includes Korean category labels.

1. Download and extract the repository ZIP. Review the files. Open a terminal in the folder containing kit.py.
2. Run these commands. Use `py -3` on Windows or `python3` on macOS and Linux if needed.

```sh
python kit.py init "../MyWorkspace"
cd "../MyWorkspace"
python ws.py plan "Build a portfolio website"
python ws.py new Portfolio --area dev --level 3
python ws.py list
python ws.py handoff Portfolio
python ws.py backup "../Backups"
python ws.py dashboard --backups "../Backups"
```

Open the printed HTML path locally. Open the installed directory in Codex to use its instructions, four skills and five optional role profiles. The kit does not require Codex for its local commands. Use `--sidebar` with init only if you want instructions for title and section assignment. Matching sections and supported app tools are required. Default behavior suggests titles only.

Use level 0 for planning, 1 for an empty project, 2 for production and 3 for software. Keep the goal, progress and next step in README.md, CHANGELOG.md and STATUS.md. Update the State: line for the dashboard. Run `python ws.py new --help` to list area options.

Verify a trusted ZIP with `python ws.py verify "path/to/snapshot.zip"`. Restore with `python ws.py restore "path/to/snapshot.zip" "../Recovered"`. Both installation and restore require a new folder. Backups are unencrypted, selective and limited to 20,000 entries and 2 GiB. Common secrets, build caches, temporary files, logs, ZIPs and Git history are excluded by name. Ordinary files can still contain secrets. Checksums do not authenticate the source. Review backups privately.

Run `python -I -B tests/test_kit.py -v` in the distribution directory to run the local checks. Installation creates no scheduled tasks and sends no data. To upgrade, test a fresh installation separately and review local customizations before migrating. See the [MIT license](../LICENSE).

From version 1.0.2, run `python ws.py open` in the installed folder to request that Codex Desktop open it. Verify the project path in the app. The command sends no chat message and makes no trust changes. The optional `--dry-run` prints a local link containing your folder path. Keep that link private. On Linux, use the folder picker in your editor.

Version 1.0.3 adds tests for Korean questions and deliverable names. The Windows checks use Python 3.12. The macOS 15 and Ubuntu 24.04 checks used version 1.0.2 with Python 3.10 and 3.12. Desktop integration was tested on Windows. With sidebar mode enabled and a trusted project, seven new chats received the correct titles and sections from ordinary requests, kept them on follow-up, and recognized four skills and five roles. Review the files before deciding whether to trust a project.

To test delegation, ask Codex to delegate a review to a named role, have the agent select a local skill and request evidence from its checks. On Windows we verified routing with `wk_router`, implementation tests with `wk_engineer`, release checks with `wk_producer`, claim verification with `wk_evidence` and handoff checks with `wk_reviewer`. The roles are instructed to report findings without editing files or contacting services. They do not enforce permissions.
