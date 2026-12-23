---
summary: Notes to yourself in the text, when they are shown and how to list them.
---
# Writer’s notes

A note is a block quote whose first line is a label in square brackets:

```markdown
> [!TODO]
> Is the storm before or after the funeral?
```

The label can be any word, such as `NOTE`, `TODO` or `CHECK`. The note starts at the left margin and continues while lines begin with `>`. It can contain any markdown, including lists.

## When notes are shown

Notes are left out of every output and the word count. To include them, add `--notes` to `ms build` or `ms watch`, or set `notes = true` in `ms.toml`.

| Output | A note appears as |
|---|---|
| HTML | a note in the margin, or a ※ mark |
| Markdown | the block quote you wrote |
| Manuscript | a Word comment on the next paragraph |

In the manuscript, a note at the end of a chapter attaches to the paragraph before it, and the notes on a front or back matter page attach to its first line.

## Reading them in the HTML

This manual sets `notes = true`. The two notes below are real ones.

> [!NOTE]
> On a wide window this sits in the margin. On a narrow one, click the ※ to open it.

The ※ button at the top right, or the `n` key, collapses all notes to their marks and opens them again. In the `chapters` and `scroll` layouts, clicking the mark of a collapsed note opens that one. In the `book` layout it opens in a window over the page.

> [!TODO]
> A longer note:
>
> - can hold a list
> - is cut short in the margin if it would run into the next one, and opens in full when clicked

## Listing them

```sh
ms build notes
```

This writes `build/<name>-notes.md`, with each note’s label, file and line number. It includes notes in hidden files, and works whether or not `notes` is set.

## Limits

A note inside a list or inside another quotation is not recognised, so it would be printed as ordinary text. `ms lint` warns about these, and about a `TODO` or `FIXME` left in the text outside a note.
