---
summary: The Word document in standard manuscript format.
---
# The manuscript

```sh
ms build docx
```

This writes `build/<name>.docx` in the standard format for submitting fiction:

- Times New Roman, 12 point, double-spaced, with one-inch margins.
- A title page with your contact details at the top left, the word count at the top right, and the title and byline centred.
- A header with your surname, a short title and the page number on every page after the title page.
- Each chapter on a new page, starting about a third of the way down.
- First lines indented, except at the start of a chapter or scene and after a heading or quotation.

The word count on the title page is rounded to the nearest hundred. Hidden chapters and missing ones are left out.

Publications differ, so check their guidelines. ms has no settings for font or spacing; change those in Word.

See [Text and formatting](#text-and-formatting) for how the manuscript shows lists, links, footnotes and other markdown.

## Title page and header

These settings in `ms.toml` are used only by the manuscript, apart from `author`:

```toml
author  = "Ines Marrow"
address = ["12 Harbour Road", "Port Elwin, ME 04000"]
email   = "ines@example.com"
phone   = "555-555-0123"
```

| Setting | Appears | If unset |
|---|---|---|
| `address`, `email`, `phone` | contact block | omitted |
| `byline` | under the title | `author` |
| `surname` | header | last word of the byline |
| `short_title` | header | `title` |

To submit under a pen name, set `byline` to the pen name. The contact block still shows `author`. The header uses the pen name’s last word unless you set `surname`.

Without an author and at least one contact detail, ms builds the manuscript and warns that the title page is sparse.

## Front matter and notes

`ms build docx --matter` includes [front and back matter](#front-and-back-matter). `ms build docx --notes` turns [writer’s notes](#writers-notes) into Word comments.
