---
summary: What ms does, what a book looks like on disk, and where to find things in this manual.
---
# Introduction

ms is a command-line tool that compiles a folder of markdown files into a book. You write one file per chapter. ms builds an HTML book you can read in a browser, a Word manuscript in standard submission format, a single markdown file, word counts, an outline and a list of your notes to yourself.

A small book looks like this:

```
my-novel/
  ms.toml              settings: title, author, and so on
  chapters/
    1-arrival.md
    2-the-letter.md
  front/               optional: dedication, epigraph
  back/                optional: about the author
  build/               what ms makes; safe to delete
```

Your files are the only source. Everything in `build/` is regenerated from them, so don’t edit anything there. One command changes your own files, `ms lint --fix`, and it takes a backup first.

This manual is itself an ms book, built from the [`demo/` folder](https://github.com/daturkel/ms/tree/main/demo) in the `chapters` layout.

## Where to look

- New to ms: [Getting started](#ch2).
- Writing: [Chapters](#ch3), [Text and formatting](#ch4), [Front and back matter](#ch5), [Summaries and hidden files](#ch6) and [Writer’s notes](#ch7).
- Producing output: [Building and previewing](#ch8), [The HTML book](#ch9), [The manuscript](#ch10) and [Markdown, stats and outline](#ch11).
- Looking something up: [Command reference](#ch14), [Settings reference](#ch15) and [Messages](#ch16).
