---
summary: What the errors and warnings mean and how to fix them.
---
# Messages

Errors stop the command. Warnings are printed and the command carries on.

## Errors

| Message | What to do |
|---|---|
| `no chapter files like 1-name.md` | run `ms` from the book’s folder, or pass `--root` |
| `two chapters are numbered` | renumber one of the two files |
| `unknown key(s) in ms.toml` | check the spelling against the [settings](#ch15) |
| `bad frontmatter` | fix the YAML; often a value with a colon needs quotes |
| `` `hidden` must be true or false `` | remove the quotes around the value |
| `unknown type` | use `dedication`, `epigraph` or no `type` |
| `template not found` | check the path, or use `chapters`, `scroll` or `book` |
| `unknown output(s)` | see the list of [outputs](#ch8) |
| `not deleting out` | set `out` to a folder that holds only build output |
| `ms.toml already exists` | the folder is already a book; `ms init` is not needed |
| `no free port` | pass `--port` with another number |

## Warnings

| Message | What to do |
|---|---|
| `has no text beyond its heading` | write the chapter, or ignore this while drafting |
| `has no text` | the same, for a front or back matter page |
| `mixes straight and curly quotes` | run `ms lint --fix` |
| `use straight quotes but chapters` | run `ms lint --fix` |
| `scene break directly under text` | add a blank line above it |
| `double space(s) between words` | delete the extra spaces |
| `this note will appear in the book` | move the note to the left margin |
| `in the text; make it a note` | turn the `TODO` into a [note](#ch7) |
| `a dedication is untitled` | remove the heading, or the `type` |
| `` `by` is only used with `` | remove `by`, or set `type: epigraph` |
| `not written; skipped in the manuscript` | expected while chapters are missing |
| `no contact details` | fill in the [title page settings](#ch10) |

## Other problems

The preview does not update
: Check that `ms watch` is still running. After changing `title`, `name` or `out`, restart it.

Symbols such as `[^1]` show up in the Word document
: The manuscript does not convert that markdown. See [Text and formatting](#ch4).

Notes are missing from the output
: Pass `--notes` or set `notes = true`.
