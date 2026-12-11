# Scrooge Stack · Setup guide

[← Back to README](../README.md)

Advanced setup, configuration, recovery and verification details.

## Requirements and installation

Targets are Codex CLI (`codex`), Antigravity CLI (`agy`), and Gemini CLI (`gemini`). Install each selected CLI and Git first. Linux additionally requires Python 3, curl, tar and sha256sum; Graphify requires an existing `graphify`, or `uv` or `pipx`; zsh is required unless skipped. Obsidian setup requires **Python 3.11+ (with venv/pip) and Node.js >=22.12 with npm** on both platforms; use `--skip-obsidian` / `-SkipObsidian` to omit it. Windows requires PowerShell 5.1 or newer, Git and the selected CLIs. Windows and WSL use independent homes and must be configured separately. No AI CLI or login shell is installed or changed.

Ubuntu or WSL:

```bash
bash install.sh --dry-run --targets codex,agy,gemini
bash install.sh --targets codex,agy,gemini
# Optional: --skip-xerj, --skip-zsh, --skip-obsidian
# Select an existing vault explicitly when auto-discovery is ambiguous:
bash install.sh --targets codex --obsidian-vault "$HOME/Documents/My Vault"
# Enable writes only after the built-in temporary tests and verified backup:
bash install.sh --targets codex --obsidian-vault "$HOME/Documents/My Vault" --obsidian-write
```

Windows 10/11, in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -DryRun -Targets codex,agy,gemini
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Targets codex,agy,gemini
# Optional: -SkipXerj, -SkipObsidian
.\install.ps1 -Targets codex -ObsidianVault 'C:\Users\you\Documents\My Vault'
.\install.ps1 -Targets codex -ObsidianVault 'C:\Users\you\Documents\My Vault' -ObsidianWrite
```

The ordered steps are Ponytail, Graphify, Deploychan, XERJ, AAS, Modern Web Guidance, Paul Irish engineering skills, ShellCheck and Oh My Zsh (Linux/WSL only), Obsidian, global instructions, then Choirboy. A failure stops the run; previously completed steps are not rolled back automatically. Correct the error and rerun. Dry-run prints intended actions without applying changes; it does not prove a download, CLI registration, or endpoint will work.

On Ubuntu/WSL, an existing ShellCheck is reused; otherwise the installer runs `sudo apt-get install -y shellcheck` (or `apt-get` as root). This may request the administrator password. If package lists are stale, run `sudo apt-get update` and retry. Check shell scripts with `shellcheck install.sh scripts/*.sh`. ShellCheck also runs on Windows when installed separately, but it checks shell scripts, not PowerShell; the PowerShell installer does not install it.

## Configuration and security

Global instructions are merged into a marked block in `~/.codex/AGENTS.md` and `~/.gemini/GEMINI.md` (shared by AGY CLI and Gemini CLI). Existing text, including Choirboy blocks, is preserved; invalid markers stop the installer. The OS-specific sources are [Linux/WSL](../prompts/linux/AGENTS.md) and [Windows](../prompts/windows/AGENTS.md). Antigravity IDE may use additional rules at `~/.gemini/config/AGENTS.md`; this installer targets the CLI and does not modify that file.

Deploychan uses the existing remote service. AGY MCP entries are merged into `~/.gemini/config/mcp_config.json`; Codex and Gemini use their respective CLI and user config. Conflicting existing entries stop the installation rather than replace them. Verify with `codex mcp get deploychan`, `gemini mcp list`, and `agy mcp list`. A registration is not proof that a remote endpoint is available; `gemini mcp list` may connect to configured servers.

XERJ is pinned to `v1.0.0-rc.100`; the official release archive and its upstream SHA-256 file are downloaded over HTTPS and compared before extraction. Both files come from the same upstream release, so this is an integrity check, not independent signature verification. Existing XERJ binaries on PATH are reused. The wrappers explicitly bind the node to loopback, use upstream authentication, and load the local `admin.key` only at MCP startup. They do not start the node automatically. Start it manually only when needed:

```bash
~/.local/share/scrooge-stack/bin/xerj-start.sh
```

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\scrooge-stack\bin\xerj-start.ps1"
```

Index only paths you have chosen using the [upstream XERJ documentation](https://www.xerj.org/docs/cli). Stop the node with Ctrl+C. Never put the admin key into an agent config.

The AAS checkout is large and copying its skills can consume significant disk space. Skills are loaded on demand by the agent, not all at once. Existing skill directories are never overwritten. Newly installed Ponytail skills require explicit user invocation. Graphify retains its upstream skill description and is required by the installed global instructions at the start of project work. Existing copies and hooks are left unchanged.

### Graphify project workflow

At the start of work on a project, the agent must load the installed `graphify/SKILL.md` and check `<project-root>/graphify-out/graph.json`. Reuse the existing graph; if absent, build it through the skill (`/graphify <project-root>` in the assistant). Update a stale graph incrementally through the skill, without rebuilding unchanged projects every session. Explore architecture, dependencies, callers and data flows with `graphify query`, `graphify path` and `graphify explain`, then verify the relevant source files before editing.

This follows the upstream [Graphify skill](https://github.com/Graphify-Labs/graphify/blob/v8/graphify/skill-codex.md) and [quickstart](https://graphiffy.com/docs). The slash workflow belongs in the assistant; it is not a shell command. Follow the skill's corpus-size gates and exclude secrets, sessions, personal archives, dependencies and build outputs. If the tool or skill is unavailable or fails, report it and continue with source inspection without claiming Graphify ran.

The rule is installed for Linux/WSL and native Windows in Codex `AGENTS.md` and Gemini/AGY `GEMINI.md`. It also directs the agent to load preserved older Graphify copies whose descriptions still say explicit-only. Rerun the installer and restart the selected agents to receive the updated managed instruction block. No hooks or project graphs are created by the installer itself.

On Linux/WSL, the installer clones missing Oh My Zsh and the two plugins, then updates only `ZSH_THEME`, `plugins`, and the `:omz:update` policy. Existing `.zshrc` requires exactly one Oh My Zsh source line; ambiguous or unsupported settings stop with an error instead of rewriting the file. A new `.zshrc` receives the required source line. Oh My Zsh's own automatic update is enabled; no background job rewrites `.zshrc`.

## GitHub publication style

Both full installers copy [github-markdown-style](../skills/github-markdown-style/SKILL.md) into each selected host's skills directory and merge its invocation rule into the global `AGENTS.md` / `GEMINI.md` instructions. Codex respects `CODEX_HOME`; AGY uses `~/.gemini/config/skills`, Gemini uses `~/.gemini/skills`. Existing skill directories and personal instructions are preserved. The `--only-obsidian` / `-OnlyObsidian` mode remains limited to Obsidian.

When creating or initializing a repository intended for GitHub, before its first publication, and before every agent-driven GitHub push (including code-only pushes), the agent must read the skill automatically. A new project's initial README uses the approved order: **centered title → short subtitle → Issues / Pull requests / Stars / Forks badges → approved cover → navigation**. Badges stay below the title and above the image, as in [Scrooge Stack](../README.md), using the violet palette from [example-git-markdown](https://github.com/SkrudjReal/example-git-markdown). If no approved image exists, the cover is omitted. Keep the README short and move advanced details to linked documentation. Issues and PRs use a compact version. Project facts and explicit user instructions take priority; supplied images are inserted unchanged unless editing is requested. Code-only pushes do not require artificial documentation changes.

The agent reads the live reference when accessible; the skill also contains offline style rules. This is a global agent instruction, not a vendor system-prompt modification or Git hook: manual shell pushes do not invoke it, and it grants no extra publication permission. After updating this checkout, rerun the full installer for the desired targets and restart the agent. Existing copies of the skill are intentionally not overwritten; review any local version before replacing it.

## Obsidian knowledge integration

To add only Obsidian to an existing setup, without reinstalling other stack components:

```bash
bash install.sh --only-obsidian --targets agy,gemini --obsidian-vault "$HOME/Documents/My Vault" --obsidian-write
```

```powershell
.\install.ps1 -OnlyObsidian -Targets 'agy,gemini' -ObsidianVault 'C:\Users\you\Documents\My Vault' -ObsidianWrite
```

This mode requires the Obsidian prerequisites below, but does not require the selected agent CLI to be installed yet. Omit the write flag for read-only setup. Run each command in its native environment; Windows and WSL need separate installations.

Both installers call the same [Python helper](../scripts/install-obsidian.py), so native Windows needs no Bash. It discovers an existing vault from the configured Codex MCP path, Obsidian's vault registry or common Documents locations (including WSL-mounted Windows profiles). It does not recursively search the whole disk or create a new vault. If none is found it skips this component with a rerun instruction; multiple candidates require `--obsidian-vault` / `-ObsidianVault`.

MCPVault is pinned to npm **0.18.3** and installed into Scrooge's user data directory. New DataWeave checkouts use official upstream commit `ddc40c68941d66943824c668ed192aced866fce8`, plus reviewed [integration](../obsidian/dataweave.patch), [portable-path](../obsidian/dataweave-portable-paths.patch) and [Windows YAML](../obsidian/dataweave-windows-yaml.patch) patches and their regression tests. The patch prunes inaccessible/system caches before vault traversal, avoids external symlinks during scans, contains generated note destinations within the vault, supplies the required atom-plan JSON contract, normalizes stored relative paths across OSes and escapes Windows source paths in YAML. It includes no personal notes, paths or credentials. Existing checkouts are reused without checkout/reset/pull; an incompatible patch or unexpected origin stops safely. Upstream attribution is retained in [DATAWEAVE-LICENSE](../obsidian/DATAWEAVE-LICENSE).

DataWeave defaults to `~/projects/mainstream/ObsidianDataWeave`; choose an existing/alternative path with `--obsidian-repo` / `-ObsidianRepo`. Dependencies use that project's venv. Linux uses upstream `install.sh --mode codex` for the Codex target; Windows configures native Python scripts directly. Local FTS5 indexing is enabled over the same vault. Its SQLite DB and staging live outside the vault under Scrooge user data, preserving any existing DataWeave config pointing to the same vault. Other vault/config conflicts are reported without replacement.

The helper registers one `mcpvault` stdio server for selected hosts, preserving other MCP entries: Codex `~/.codex/config.toml` (or CODEX_HOME), AGY `~/.gemini/config/mcp_config.json`, Gemini `~/.gemini/settings.json`. A compatible existing MCP entry is retained, including already-authorized write access. A conflicting server stops installation. Config changes get timestamped backups. Eleven read tools are automatically approved for new Codex entries; mutations retain Codex confirmation. AGY/Gemini retain their host's normal approval policy.

The generated `obsidian-dataweave-codex` skill in each selected host's skills directory records machine-specific vault/repo/venv paths and supports all nine knowledge workflows: source-backed search and summary, research saving, atomization, MOCs, related notes, duplicate previews, incremental FTS5 and Wiki compile/update. Existing user-authored skills are not overwritten; review them or skip this component if a conflict is reported. Native semantic rewrite/compile uses an already-installed Codex (`--backend codex`); AGY/Gemini can use interactive MCP and non-LLM plan/render/index workflows, but DataWeave has no agy/gemini rewrite backend.

The helper also merges a separate `scrooge-obsidian` instruction block into Codex `AGENTS.md` and/or shared `~/.gemini/GEMINI.md`. Existing instructions, including the full-stack block, are preserved; reruns update only the Obsidian block.

**Safety:** new installations are read-only. Explicit write enablement first runs real stdio and native DataWeave probes against temporary vaults, then copies and SHA-256 verifies the selected vault before changing MCP args. Snapshots are under `<obsidian-data>/backups/`; `.smart-env`, `.git` and `.trash` are excluded, symlinks are preserved without following them, and the sibling manifest records hashes/exclusions. A later ordinary rerun preserves previously enabled writes and does not produce another backup. Before later bulk work, make a fresh backup and obtain explicit approval after a path/link-impact preview. Agent instructions are not an OS sandbox around trusted MCP clients.

Obsidian and its REST API plugin need not run. No additional MCP server, port, embedding model or Smart Connections is installed. The upstream NotebookLM Python dependency is installed, but no account login, browser or Google Drive setup is initiated. No LLM generation is invoked by installer smoke tests. The real vault is only read/indexed/backed up during installation; mutations are tested only in temporary fixtures.

After installation restart Codex/your selected agent and reload the IDE extension. CLI and IDE share configuration only on the same host/HOME/CODEX_HOME; run the appropriate installer separately for native Windows and WSL. For native Windows Python workflows, set `$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'` in that terminal before invoking DataWeave; the installer does this for its child processes automatically.

Example prompts:

1. “Найди мои заметки об AI-агентах, обобщи и укажи источники”.
2. “Сохрани это исследование с источниками, тегами и ссылками на существующие заметки”.
3. “Разбей эту заметку на атомарные Zettelkasten-заметки, обнови MOC и сохрани исходник”.
4. “Найди связанные и пересекающиеся заметки; покажи план объединения, ничего не удаляй”.
5. “Обнови FTS5 и добавь новый материал в LLM Wiki, затем проверь ссылки”.

See [Obsidian verification](../obsidian/VERIFICATION.md) for commands, actual results and limits.

## Choirboy and personal memory

The public Choirboy checkout contains its author's personal lore. The default last step only stages that checkout; it never activates its context. To enable Choirboy, first review and replace the upstream `lore.md`, `user.md` and other personal material with your own actual project context, verify the upstream installer and create a nonempty `.scrooge-personalized` file in that checkout. On Windows, install PowerShell 7 (`pwsh`) before activation; this prevents the upstream bootstrapper from installing it automatically. Then rerun with `--choirboy-source /path/to/personalized/checkout` or `-ChoirboySource 'C:\path\to\personalized\checkout'`. The marker is an acknowledgement, not proof that every file was personalized. Choirboy's official installer runs last and manages its own blocks; inspect its changes and use its uninstall instructions if needed. Never edit persistent memory without the owner's explicit request.

## Updates, rollback and troubleshooting

Reruns reuse existing Git checkouts and skill directories; they do not automatically update source checkouts. Review upstream changes before manually updating a clean checkout, then reinstall deliberately. Existing configuration files are backed up with `.bak.<timestamp>` before Scrooge changes them. To roll back, close the agent, compare the backup with the current file, and restore only the desired version; remove Scrooge's marked prompt block and MCP entries with the corresponding agent CLI if appropriate. Remove only skill directories and source checkouts you intentionally installed, not pre-existing ones. For Choirboy use the upstream uninstaller. XERJ data is separate from the binary and should only be deleted deliberately.

If a selected CLI or prerequisite is missing, install it and rerun. A failed clone can leave a partial directory: inspect it and move it aside before retrying. For malformed JSON or conflicting MCP entries, repair the named file manually; the installer does not overwrite the conflicting entry. For ambiguous `.zshrc` settings, resolve them manually before rerunning. Check connectivity and authentication separately when a configured MCP server cannot connect.

## Verification and limitations

The repository includes isolated Linux tests and a Windows PowerShell 5.1 mocked integration test; run `python3 -m unittest discover -s tests -v` and `powershell -NoProfile -File .\tests\windows-integration.ps1`. Their coverage does not prove real installations of every upstream version or architecture. ARM64, PowerShell 7, complete real Windows installations, and live Gemini CLI connections need platform-specific verification. Real Codex and AGY configuration discovery and XERJ MCP initialization were checked in isolated Linux homes; other installer dependencies in those runs were mocked. Most upstream Git checkouts are not version pinned; Obsidian pins are documented above. Review upstream content and update policy. No background service or custom MCP server is supplied.

The original single archived-skill installer remains available as `scripts/install-archived-skill.sh`; see [skills/README.md](../skills/README.md). Attribution and licenses of upstream components remain with their respective authors.

## Modern Web Guidance

Both installers run the shared `scripts/install-modern-web.py` helper before Obsidian and Choirboy. It clones the [official distribution](https://github.com/GoogleChrome/modern-web-guidance), checks its origin on reruns, and copies the `modern-web-guidance` skill, bundled guides and upstream license to each selected agent's existing skills location. Existing skill directories are preserved. No MCP server, browser, agent plugin hooks or experimental feature opt-ins are added. Python 3.9+, Node.js 22+ and npm/npx are required; the skill invokes the upstream CLI with `npx` and may download its current release on first use.

Install just this component, without rerunning the rest of the stack:

```bash
python3 scripts/install-modern-web.py --targets codex,agy --dry-run
python3 scripts/install-modern-web.py --targets codex,agy
```

```powershell
py -3 scripts/install-modern-web.py --targets codex,agy --dry-run
py -3 scripts/install-modern-web.py --targets codex,agy
```

Restart agents to load updated global instructions. Both platform prompts explicitly require loading `modern-web-guidance/SKILL.md` for every task that writes or changes web UI, HTML, CSS or browser JavaScript, including framework components. The agent must search and retrieve matching guides before implementation and check its changes against them afterwards, without waiting for an explicit request. Backend-only, infrastructure and documentation-only tasks are excluded. This is an agent instruction, not a tool hook that mechanically enforces every invocation. Browser support defaults to Baseline Widely available unless the project specifies another target. Check the real CLI separately from installation:

```bash
npx -y modern-web-guidance@latest search "light dismiss dialog"
npx -y modern-web-guidance@latest retrieve light-dismiss-a-dialog
```

Use `npx.cmd` in Windows PowerShell if script execution policy blocks `npx.ps1`. A search must return relevant IDs; retrieval must return the selected guide and compatibility information. These checks prove CLI operation, not that an already running agent has discovered the new skill. Upstream CLI telemetry can be disabled with `DISABLE_TELEMETRY=1`; see the [upstream privacy notes](https://github.com/GoogleChrome/modern-web-guidance#-telemetry--privacy).

As with the other skill sources, reruns reuse the checkout and preserve installed skills rather than update them. To update, review upstream changes, update the clean source checkout, back up the installed skill and deliberately replace only that skill. To roll back, remove only the newly installed `modern-web-guidance` directories and its source checkout; no agent configuration is changed.

## Paul Irish engineering skills

Both installers run the shared `scripts/install-paulirish-skills.py` helper right after Modern Web Guidance. It clones [paulirish/skills](https://github.com/paulirish/skills), verifies its origin on reruns, and installs the curated 6-skill review/architecture subset into each selected agent's skills directory (skipping `.claude` artifacts and preserving existing skills):

- `grizzled-red-teaming` ("Grizz" — skeptical read-only adversarial critic; passes `grizz.md` verbatim)
- `accretion-bouncer` (diff/file anti-bloat auditor; passes `accretion_bouncer.md` verbatim)
- `codebase-reckoning` (structural simplification for overgrown repositories)
- `rethink` (code-blind from-scratch v2 design + v1-vs-v2 comparison)
- `lexicon` (domain vocabulary authoring, audit and naming critique)
- `authoring-agentic-skills` (balancing deterministic scripts vs. agentic instructions)

Only the core 6 are installed by default to avoid duplicating already-installed stack capabilities (`modern-web-guidance`, `keenable-cli`, Chrome extensions) and to stay within host skill-context budgets. To install only this component, a custom subset, or all upstream skills:

```bash
python3 scripts/install-paulirish-skills.py --targets codex,agy --dry-run
python3 scripts/install-paulirish-skills.py --targets codex,agy
python3 scripts/install-paulirish-skills.py --targets agy --all
```

```powershell
py -3 scripts/install-paulirish-skills.py --targets codex,agy --dry-run
py -3 scripts/install-paulirish-skills.py --targets codex,agy
py -3 scripts/install-paulirish-skills.py --targets agy --all
```

Restart selected agents to pick up the new skills and updated global instructions. To roll back, remove only the installed skill directories and the `sources/paulirish-skills` checkout.

## Keenable web search

Both installers register `keenable` for every selected agent (Codex, Antigravity, Gemini CLI) and copy the official [keenable-cli skill](https://app.keenable.ai/SKILL.md). Existing skills and conflicting MCP entries are preserved; conflicts stop installation. Restart agents after setup.

The bundled skill documents the optional Keenable CLI; the stack uses remote MCP and does not require or install that binary. The system instructions prefer `search_web_pages` and `fetch_page_content`, with fallback when unavailable. Existing built-in web tools remain enabled.

The default endpoint is `https://api.keenable.ai/mcp-public`, the [official keyless preset endpoint](https://docs.keenable.ai/mcp-server.md#keyless-endpoint-for-listings-and-presets). No login or API key is needed. For organization limits, configure your client's private `X-API-Key` header using the [official instructions](https://docs.keenable.ai/mcp-server.md). Never commit credentials. An existing authenticated configuration is preserved and must be reconciled manually if its endpoint differs.

After restart, check that both tools are listed, search for a current documentation topic, then fetch one result. A successful installer registration alone does not prove model tool use. On 429, respect Retry-After and retry once; on repeated 429 or 402, report the limit.
