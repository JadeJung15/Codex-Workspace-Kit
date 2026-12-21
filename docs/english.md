# Codex Workspace Kit

This kit is built and tested for Windows. Use Python 3.10 or later to organize local projects, resume work, view progress and test backups. The command line uses only the standard library. The interface includes Korean category labels.

1. Download and extract the repository ZIP. Review the files. Open a terminal in the folder containing kit.py.
2. Run these commands in PowerShell. Use `py -3` if `python` is unavailable.

```powershell
python kit.py init "../MyWorkspace"
cd "../MyWorkspace"
python ws.py plan "Build a portfolio website"
python ws.py new Portfolio --area dev --level 3
python ws.py list
python ws.py handoff Portfolio --brief
python ws.py backup "../Backups"
python ws.py dashboard --backups "../Backups"
```

Open the printed HTML path locally. Open the installed directory in Codex to use its instructions, five skills and five optional role profiles. The kit does not require Codex for its local commands. Use `--sidebar` with init only if you want instructions for title and section assignment. Matching sections and supported app tools are required. Default behavior suggests titles only.

## Fix a bug in Codex

Send `$wk-fix` in a chat for the installed workspace. Add the project name or symptom if needed. For example, try `$wk-fix Portfolio save button`. Use `$wk-fix check only` for a read-only diagnosis.

The skill requests a read-only engineering diagnosis, a minimal local fix in the parent chat and an independent review. The app needs to support project roles for the two reviews. If a role is unavailable, the skill reports the limitation. Review the project before deciding whether to trust it.

## Workspace commands

The default instructions favor focused reads and reuse of verified results for unchanged inputs. Required tests and independent reviews still apply. At a milestone in a long chat, use the project notes to resume in a new chat. The kit does not change application settings or enforce a token budget.

The `--brief` option keeps the full README and STATUS. For a changelog longer than 1,200 characters it shows the first 240 and last 900 characters with an omission notice. Omit the option for full history or when earlier decisions matter.

Use level 0 for planning, 1 for an empty project, 2 for production and 3 for software. Keep the goal, progress and next step in README.md, CHANGELOG.md and STATUS.md. Update the State: line for the dashboard. Run `python ws.py new --help` to list area options.

Verify a trusted ZIP with `python ws.py verify "path/to/snapshot.zip"`. Restore with `python ws.py restore "path/to/snapshot.zip" "../Recovered"`. Both installation and restore require a new folder. Backups are unencrypted, selective and limited to 20,000 entries and 2 GiB. Common secrets, build caches, temporary files, logs, ZIPs and Git history are excluded by name. Ordinary files can still contain secrets. Checksums do not authenticate the source. Review backups privately.

Run `python -I -B tests/test_kit.py -v` in the distribution directory to run the local checks. Installation creates no scheduled tasks and sends no data. To upgrade, test a fresh installation separately and review local customizations before migrating. See the [MIT license](../LICENSE).

On Windows, run `python ws.py open` in the installed folder to request that Codex Desktop open it. Verify the project path in the app. The command sends no chat message and makes no trust changes. The optional `--dry-run` prints a local link containing your folder path. Keep that link private.
