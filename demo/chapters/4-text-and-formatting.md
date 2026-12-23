---
summary: Scene breaks, emphasis, punctuation, and which markdown each output can handle.
---
# Text and formatting

Chapters are written in markdown. A blank line separates paragraphs, and lines that are next to each other are joined into one.

## Emphasis

```markdown
*italic* or _italic_
**bold** or __bold__
```

## Scene breaks

Put `---`, `***` or `* * *` on its own line, with a blank line above it. Without the blank line, markdown reads `---` as underlining and turns the line above into a heading. `ms lint` warns about this. In the manuscript a scene break is a centred `#`.

## Quotes and dashes

In the HTML and the manuscript, straight quotes become curly, `--` becomes an en dash and `---` inside a line becomes an em dash. Three dots become an ellipsis in the HTML only.

The markdown output keeps your text as typed. To curl the quotes in your own files, use [`ms lint --fix`](#ch12).

## Headings within a chapter

`## ` and deeper headings are subheadings inside a chapter. They do not appear in the contents.

## What the manuscript can handle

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

## Images

ms does not copy or embed images. An image with a web address shows in the HTML while the reader is online. A local path is resolved from the folder the HTML file is in, so you would need to put the image in `build/` yourself and send it along with the book.
