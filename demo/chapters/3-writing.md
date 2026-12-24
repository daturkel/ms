---
summary: Markdown in ms, notes to yourself, and editor themes.
---
# Writing

## Text and formatting

Chapters are written in markdown. A blank line separates paragraphs, and lines that are next to each other are joined into one.

### Emphasis

```markdown
*italic* or _italic_
**bold** or __bold__
```

### Scene breaks

Put `---`, `***` or `* * *` on its own line, with a blank line above it. Without the blank line, markdown reads `---` as underlining and turns the line above into a heading. `ms lint` warns about this. In the manuscript a scene break is a centred `#`.

### Quotes and dashes

In the HTML and the manuscript, straight quotes become curly, `--` becomes an en dash and `---` inside a line becomes an em dash. Three dots become an ellipsis in the HTML only.

The markdown output keeps your text as typed. To curl the quotes in your own files, use [`ms lint --fix`](#curling-quotes).

### Headings within a chapter

`## ` and deeper headings are subheadings inside a chapter. They do not appear in the contents.

### What the manuscript can handle

The manuscript is built for prose. It understands a smaller set of markdown than the HTML does, and prints anything else as typed, symbols and all.

| You write | HTML | Manuscript |
|---|---|---|
| Paragraphs, headings, scene breaks | yes | yes |
| Italic and bold | yes | yes |
| Block quotes | yes | yes, indented |
| Inline code | yes | left as typed, with backticks |
| Links and images | yes | left as typed |
| Lists and tables | yes | left as typed |
| Code blocks | yes | left as typed |
| Footnotes | yes | left as typed |
| Line breaks inside a paragraph | two trailing spaces or `<br>` | no |

Check the manuscript before sending it if your book uses anything in the lower rows.

### Images

ms does not copy or embed images. An image with a web address shows in the HTML while the reader is online. A local path is resolved from the folder the HTML file is in, so you would need to put the image in `build/` yourself and send it along with the book.

## Writer’s notes

A note is a block quote whose first line is a label in square brackets:

```markdown
> [!TODO]
> Is the storm before or after the funeral?
```

The label can be any word, such as `NOTE`, `TODO` or `CHECK`. The note starts at the left margin and continues while lines begin with `>`. It can contain any markdown, including lists.

### When notes are shown

Notes are left out of every output and the word count. To include them, add `--notes` to `ms build` or `ms watch`, or set `notes = true` in `ms.toml`.

| Output | A note appears as |
|---|---|
| HTML | a note in the margin, or a ※ mark |
| Markdown | the block quote you wrote |
| Manuscript | a Word comment on the next paragraph |

In the manuscript, a note at the end of a chapter attaches to the paragraph before it, and the notes on a front or back matter page attach to its first line.

### Reading them in the HTML

This manual sets `notes = true`. The two notes below are real ones.

> [!NOTE]
> On a wide window this sits in the margin. On a narrow one, click the ※ to open it.

The ※ button at the top right, or the `n` key, collapses all notes to their marks and opens them again. In the `chapters` and `scroll` layouts, clicking the mark of a collapsed note opens that one. In the `book` layout it opens in a window over the page.

> [!TODO]
> A longer note:
>
> - can hold a list
> - is cut short in the margin if it would run into the next one, and opens in full when clicked

### Listing them

`ms lint` warns about each note with its file and line. For the text of each one, build the list:

```sh
ms build notes
```

This writes `build/<name>-notes.md`, with each note’s label, file and line number. It includes notes in hidden files, and works whether or not `notes` is set.

### Limits

A note inside a list or inside another quotation is not recognised, so it would be printed as ordinary text. `ms lint` warns about these, and about a `TODO` or `FIXME` left in the text outside a note.

## Typora themes

The repository’s [`extras/typora`](https://github.com/daturkel/ms/tree/main/extras/typora) folder has a light theme, `ms.css`, and a dark one, `ms-dark.css`, with the same typography as the HTML book. They are for Typora 1. Open the theme folder from Preferences, Appearance, copy the files there, and choose one from the Themes menu.

To style writer’s notes in Typora, turn on “GitHub Style Alert” in Preferences, Markdown. Typora knows the labels `NOTE`, `TIP`, `IMPORTANT`, `WARNING` and `CAUTION`. A note with another label looks like an ordinary quotation there.
