# Contributing a skill

## Folder layout

```
skills/<skill-name>/
  SKILL.md          # required: front matter with name and description, then the instructions
  INSTALL.md        # how players add it
  references/*.md   # optional deeper notes, linked from SKILL.md
  scripts/          # optional, see the safety rules
```

- `name` in the front matter matches the folder name: lowercase words joined by hyphens.
- Keep `SKILL.md` short and link to `references/` for detail.
- Put a version in the `SKILL.md` title and a line about what changed in your pull request.
- Mark facts as **confirmed** (tested in game, with the version) or **unconfirmed**.

## To add or update a skill

1. Fork this repo and create a branch.
2. Add or change a folder under `skills/`.
3. Open a pull request saying what the skill does, what you tested in game, and which game version you tested.

Maintainers review every pull request before it is merged. A zip for each skill is attached to a release.

## Safety rules (pull requests that break them are closed)

- **No game files and no unpackers.** Don't include anything copied from the game's install folder or archive, and no tools that decode, patch or repack it.
- **Scripts must be readable source** (Python, PowerShell…). No binaries, installers, obfuscated or minified code. No network access, no downloads, nothing that runs other programs or touches files outside the folder the user points it at.
- **No hidden instructions.** A skill may not tell the assistant to send data anywhere, change system settings, hide what it does, or ignore the user.
- **No secrets or personal data:** no keys, tokens, Steam ids, email addresses or user paths.
- **Your own work only,** or work whose author agreed to share it here. Credit them.

## Reporting a problem

Open an issue with the skill name, your game version and the relevant `skipped` or `mod:` lines from `dirttown.log`.
