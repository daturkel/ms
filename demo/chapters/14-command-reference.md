---
summary: Every command and option.
---
# Command reference

```
ms [--root DIR] [--config FILE] [--chapters DIR] [--out DIR] COMMAND
```

The options in brackets go before the command.

| Option | Meaning |
|---|---|
| `--root DIR` | the book’s folder. Default: the current folder |
| `--config FILE` | the settings file. Default: `ms.toml` |
| `--chapters DIR` | the chapter folder |
| `--out DIR` | the output folder |
| `--version` | print the version |
| `--help` | print help; also works after a command |

## Commands

| Command | Does |
|---|---|
| `ms init` | create `ms.toml`, a first chapter and the matter folders |
| `ms build [OUTPUT...]` | build the named outputs, or the default set |
| `ms watch [OUTPUT...]` | build, serve and rebuild on changes. Default output: `html` |
| `ms lint [--fix]` | report problems; `--fix` curls quotes |
| `ms snapshot` | zip the book’s folder into `snapshots/` |
| `ms clean` | delete the output folder |

Outputs are `md`, `html`, `stats`, `outline`, `notes`, `docx` and `all`.

## Options for build and watch

| Option | Meaning |
|---|---|
| `--notes` | include writer’s notes |
| `--matter` | include front and back matter in the manuscript |

`ms watch` also takes `--open`, `--port` and `--interval`, described in [Building and previewing](#ch8).
