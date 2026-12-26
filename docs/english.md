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
python ws.py handoff Portfolio --context
python ws.py backup "../Backups"
python ws.py dashboard --backups "../Backups"
```

Open the printed HTML path locally. Open the installed directory in Codex to use its instructions, six skills and five optional role profiles. The kit does not require Codex for its local commands. Use `--sidebar` with init only if you want instructions for title and section assignment. Matching sections and supported app tools are required. Default behavior suggests titles only.

With sidebar mode enabled, version 1.5.2 assigns kit updates to 🖥️ 시스템 관리. The desktop instructions check the current chat, resolve a unique section and verify both the new title and placement. Emoji presentation marks and repeated spaces are ignored when matching. Missing or ambiguous sections leave the chat unchanged. Existing custom placements and pins are preserved.

## Fix a bug in Codex

Send `$wk-fix` in a chat for the installed workspace. Add the project name or symptom if needed. For example, try `$wk-fix Portfolio save button`. Use `$wk-fix check only` for a read-only diagnosis.

The skill requests a read-only engineering diagnosis, a minimal local fix in the parent chat and an independent review. The app needs to support project roles for the two reviews. If a role is unavailable, the skill reports the limitation. Review the project before deciding whether to trust it.

## Workspace commands

The default instructions favor focused reads and reuse of verified results for unchanged inputs. Required tests and independent reviews still apply. At a milestone in a long chat, use the project notes to resume in a new chat. The kit does not change application settings or enforce a token budget.

Version 1.3.0 handles simple questions without a project search. Use `handoff Portfolio --context` for area and project instructions, a Git marker check, project notes and verification of registered files. Both `--context` and the notes-only `--brief` keep README and STATUS intact. For a changelog longer than 1,200 characters they show the first 240 and last 900 with an omission notice. Omit the options for full history.

To include one non-sensitive file, record a line like `- SHA256 · output/items.csv · HASH` in the project's STATUS.md. Replace HASH with the reviewed file's 64-digit SHA-256 hex digest. Run `python ws.py handoff Portfolio --context --artifact output/items.csv`. The path is relative to the project. Only a regular UTF-8 txt, csv, tsv or md file up to 8,192 bytes can be shown, and all records must match. If a check fails, review the original before updating any record. A digest does not establish trust or filter personal content.

Use level 0 for planning, 1 for an empty project, 2 for production and 3 for software. Keep the goal, progress and next step in README.md, CHANGELOG.md and STATUS.md. Update the State: line for the dashboard. Run `python ws.py new --help` to list area options.

Verify a trusted ZIP with `python ws.py verify "path/to/snapshot.zip"`. Restore with `python ws.py restore "path/to/snapshot.zip" "../Recovered"`. Both installation and restore require a new folder. Backups are unencrypted, selective and limited to 20,000 entries and 2 GiB. Common secrets, build caches, temporary files, logs, ZIPs and Git history are excluded by name. Ordinary files can still contain secrets. Checksums do not authenticate the source. Review backups privately.

Version 1.5.1 includes projects named `Temp`, `99_Temp` or `node_modules` directly under an area. Temporary files and dependencies inside projects are still excluded. The key names `id_rsa` and `id_ed25519` remain excluded and cannot be used for new projects. If an older backup omitted a project, make a fresh backup from the original files and check the restored copy. Both `plan` and `new --topic` now classify “build a music app” as software development at level 3.

Run `python -I -B tests/test_kit.py -v` in the distribution directory to run the local checks. Installation creates no scheduled tasks and sends no data. See the [MIT license](../LICENSE).

On Windows, run `python ws.py open` in the installed folder to request that Codex Desktop open it. Verify the project path in the app. The command sends no chat message and makes no trust changes. The optional `--dry-run` prints a local link containing your folder path. Keep that link private.

## Update an existing workspace

Open the installed kit root in Codex, save your work and start a fresh chat. Ask **Update the kit** or **업데이트해줘**. The `wk-update` skill checks the public stable release, backs up before changes, and attempts rollback on error. Ask **Check the kit version only** for a read-only version check.

For versions through 1.4.0, send this once before starting a new chat. No manual download or terminal input is required.

> Link only the kit update skill in this workspace. Verify kit.py from stable in public GitHub repository 1505137205 and use link-skill. Keep the installed version for now.

This trusts the public repository publisher to run code on your machine. The updater uses anonymous HTTPS requests to the GitHub API, checks Git blob IDs against one commit and sends no project files. It requires network access and permission to write beside the workspace. Codex may prompt for approval. Keep the backup and review the result if recovery cannot finish.

Starting in 1.5.3, a matching program in the commit's changed files can finish a check in one request. Otherwise the updater checks the pinned tree and downloads only files it cannot match locally. The command reports its request count. Upgrading from 1.5.3 to 1.5.4 takes three API requests when the installed policy and license match the release. Each mismatch requires one more request. Local settings are preserved. Anonymous requests share a limit by public IP. If GitHub limits requests, wait until the time shown in Korea Standard Time (UTC+9) before asking again. The fallback wait is at least one minute. Repeated limits may require a longer wait. Older update skills may only show HTTP 403 until upgraded.

### Offline option using an extracted release

Version 1.5.4 supports official releases 1.0.0 through 1.0.3, 1.1.0, 1.2.0, 1.3.0, 1.4.0, 1.5.0, 1.5.1, 1.5.2 and 1.5.3. Save your work and pause editors and sync tools. Extract the latest ZIP outside your workspace. Review the release, open PowerShell beside the new kit.py and replace the example path with the folder containing your existing ws.py.

```powershell
python kit.py update "../MyWorkspace"
```

Append `--dry-run` to preview changes first. The updater verifies a selective backup before replacing ws.py and untouched built-in instructions or skills. It keeps projects, policy, local settings, roles and sidebar choice. Edited templates and removed skills are skipped. Compare skipped files against a fresh installation if you need new defaults. A modified or unknown ws.py stops the update. Repeating an up-to-date install creates no extra backup.

Keep the sibling MyWorkspace.kit-updates directory private and alongside the original installation. The ZIP has the exclusions and limits described above. Updates run locally. File replacement errors trigger a rollback attempt. After an interruption, run update once to recover and again to upgrade.

To undo the latest update or retry recovery, run `python kit.py rollback "../MyWorkspace"` from the same distribution. It restores only files changed by the updater. Close locked files first. If a changed file has since been edited or the backup is damaged, recovery stops. Keep both copies and compare them. Use `python kit.py verify "path/to/snapshot.zip"` and `python kit.py restore "path/to/snapshot.zip" "../Recovered"` to check a trusted backup and restore its contents separately.
