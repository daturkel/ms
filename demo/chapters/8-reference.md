---
summary: Every command, option and setting.
---
# Reference

## Commands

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

| Command | Does |
|---|---|
| `ms init` | create `ms.toml`, a first chapter and the matter folders |
| `ms build [OUTPUT...]` | build the named outputs, or the default set |
| `ms watch [OUTPUT...]` | build, serve and rebuild on changes. Default output: `html` |
| `ms lint [--fix]` | report problems; `--fix` curls quotes |
| `ms snapshot` | zip the book’s folder into `snapshots/` |
| `ms clean` | delete the output folder |

Outputs are `md`, `html`, `stats`, `outline`, `notes`, `docx` and `all`.

### Options for build and watch

| Option | Meaning |
|---|---|
| `--notes` | include writer’s notes |
| `--matter` | include front and back matter in the manuscript |

`ms watch` also takes `--open`, `--port` and `--interval`, described under [Previewing](#previewing).

## Settings

Settings are in `ms.toml` in the book’s folder, written as [TOML](https://toml.io). All are optional. An unknown key stops the build, which catches typos. A command-line option overrides the file for that run.

### Book and output

| Key | Default | Meaning |
|---|---|---|
| `title` | `"Untitled"` | the book’s title |
| `author` | empty | your name |
| `name` | from the title | base name of the output files |
| `chapters` | `"chapters"` | the chapter folder |
| `out` | `"build"` | the output folder |
| `outputs` | `["md", "html", "stats"]` | what `ms build` makes |
| `template` | `"chapters"` | `chapters`, `scroll`, `book` or a path to a file |
| `notes` | `false` | include writer’s notes |
| `snapshots` | `"snapshots"` | where snapshots go |

The `front` and `back` folder names are fixed.

### Manuscript

| Key | Default | Meaning |
|---|---|---|
| `docx_matter` | `false` | include front and back matter |
| `address` | empty | a list of lines |
| `email` | empty | |
| `phone` | empty | |
| `byline` | `author` | name under the title |
| `surname` | last word of the byline | name in the page header |
| `short_title` | `title` | title in the page header |

### Example

```toml
title    = "The Lighthouse"
author   = "Ines Marrow"
outputs  = ["md", "html", "docx"]
template = "book"

address = ["12 Harbour Road", "Port Elwin, ME 04000"]
email   = "ines@example.com"
```
