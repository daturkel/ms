---
summary: The ms.toml settings, grouped by what they do, and how command-line flags override them.
---
# Configuration

Settings live in `ms.toml`, in the book’s folder. Every setting is optional, and `ms init` writes the file with the less common ones commented out. A flag on the command line overrides the file for that run.

## The book

- `title` and `author` appear in the outputs. The title also becomes the base name of the output files.
- `name` sets that base name explicitly, instead of a slug of the title.
- `chapters` is the folder holding the chapter files, `chapters` by default.
- `out` is the output folder, `build` by default. `snapshots` is where snapshot zips go.
- `outputs` is the list of outputs a bare `ms build` makes.
- `template` picks the HTML layout.

`--chapters` and `--out` set the first and the fifth of these from the command line, and `--root` runs ms against another folder, so you needn’t change directory first.

## The manuscript

These feed the title page and the running header of the `.docx`:

- `address` is a list of lines, and `email` and `phone` are single values.
- `byline` is the name printed under the title, for when you publish under a pen name. It defaults to `author`.
- `surname` is the name in the page header. It defaults to the last word of the byline.
- `short_title` is the title in the page header. It defaults to the full title.
- `docx_matter` puts the front and back matter pages in the manuscript. It is `false` by default, and `--matter` turns it on for one run.

Without any contact details, ms still builds the manuscript but warns that the title page will be sparse.

## A complete example

```toml
title   = "The Lighthouse"
author  = "Ines Marrow"
outputs = ["md", "html", "docx"]
template = "book"

address = ["12 Harbour Road", "Port Elwin, ME 04000"]
email   = "ines@example.com"
phone   = "555-555-0123"
```

Unknown keys are an error, so a typo is caught rather than silently ignored.
