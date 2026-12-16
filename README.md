# bookbuild

Compile a folder of numbered markdown chapters into:

- `build/master.md`: one markdown file with a title block
- `build/book.html`: a paginated, themed HTML book with a table of contents
- `build/stats.md`: per-chapter and total word and page counts
- `build/manuscript.docx`: a standard-format manuscript (Times 12pt, double-spaced, title page, running header)

## Install

```sh
uv tool install --editable ~/code/bookbuild   # puts `book` on your PATH
```

## Use

```sh
mkdir my-novel && cd my-novel
book init            # writes book.toml and chapters/1-first-chapter.md
book build           # md + html + stats
book watch           # rebuild on change and serve with live reload
book docx            # manuscript-format Word file (separate from build)
book lint            # report straight quotes; `book lint --fix` curls them (snapshots first)
book snapshot        # timestamped zip of the project source
book clean           # delete build/
book --help
```

Chapters are named `1-foo.md`, `2-bar.md`, ... Numbers may have gaps; gaps become
placeholders (skipped in the docx). Each chapter starts with a `# Title`, which may
contain inline markdown. Scene breaks are `---`, `***` or `* * *` on their own line,
with a blank line above.

Settings live in `book.toml` (title, author, contact details for the manuscript, ...).
`template = "template.html"` swaps in your own HTML template; the bundled one is
`src/bookbuild/templates/default.html`. Typora themes that match the HTML are in `typora/`.

## Develop

```sh
uv run pytest
```
