---
summary: What ms is for, the one-way idea behind it, and how this page was made.
---
# What ms does

ms turns a folder of markdown chapters into a book. You write plain text files, numbered so they sort in order, and ms compiles them into a single markdown file, an HTML book, a table of word counts, an outline, and a standard-format manuscript as a Word document.

The idea is one-way. Your chapters are the only source, and the outputs are disposable: delete the build folder whenever you like and make it again. ms never rewrites your writing, with one exception that you ask for by name (`ms lint --fix`, which curls straight quotes, and takes a snapshot first). That keeps the workflow simple. Write anywhere you can edit a text file, whether that’s a phone, a synced folder or a laptop, and build later, when you’re at a computer.

This page is a demonstration. It is the HTML output of ms, built from a small book in the `demo/` folder of the repository, in the default `chapters` layout: a contents list at the side and one chapter at a time. Every chapter here begins with a `summary:` line of frontmatter, so building this book’s outline gives you a one-page map of it.

What follows covers the same ground as the README, in more detail: installing, how chapters are named and numbered, summaries and the outline, each output, configuration, the three HTML layouts, and the commands you’ll use day to day.
