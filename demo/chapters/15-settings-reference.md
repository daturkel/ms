---
summary: Every key in ms.toml, with its default.
---
# Settings reference

Settings are in `ms.toml` in the book’s folder, written as [TOML](https://toml.io). All are optional. An unknown key stops the build, which catches typos. A command-line option overrides the file for that run.

## Book and output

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

## Manuscript

| Key | Default | Meaning |
|---|---|---|
| `docx_matter` | `false` | include front and back matter |
| `address` | empty | a list of lines |
| `email` | empty | |
| `phone` | empty | |
| `byline` | `author` | name under the title |
| `surname` | last word of the byline | name in the page header |
| `short_title` | `title` | title in the page header |

## Example

```toml
title    = "The Lighthouse"
author   = "Ines Marrow"
outputs  = ["md", "html", "docx"]
template = "book"

address = ["12 Harbour Road", "Port Elwin, ME 04000"]
email   = "ines@example.com"
```
