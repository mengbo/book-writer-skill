// Chinese trade book interior: novels, memoir, narrative and general non-fiction.
// `book.py export pdf` builds a Chinese book with this file. It can also be used directly:
//   #import "trade-zh.typ": *
//   #show: book.with(title: "书名", author: "作者")
//   = 第一章
// Tested with Typst 0.15. See references/print_layout.md in the book-writer skill.
//
// Differences from trade.typ (see docs/zh/PLAN.md 6.5 for the measurements):
// - Chinese font first in the font list. With a Latin font first, 破折号 (——) is
//   only 1.48em and … only 1.5em, because those code points come from the Latin face.
// - lang/region set to zh/CN, so line-start rules (禁则) and punctuation
//   compression apply; overhang is off (Chinese books rarely hang end punctuation).
// - Every paragraph gets a two-character first-line indent (all: true) and the
//   line spacing is looser, because the default is too tight for Chinese.
// - No small caps: CJK has none. Running heads use plain text.

#let serif = ("Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", "SimSun", "Libertinus Serif")

// Plain text of a heading, for the page-fill checker.
#let plain(it) = {
  if type(it) == str { it }
  else if it.has("text") { it.text }
  else if it.has("children") { it.children.map(plain).join("") }
  else if it.has("body") { plain(it.body) }
  else if it == [ ] { " " }
  else { "" }
}

// Excludes the current page from the page-fill check.
#let nofill() = context [#metadata(here().page())<bw-nofill>]

// A scene break. A visible ornament, so the break is never lost at the top or bottom of a page.
// Defined here so Markdown scene breaks (---) converted by Pandoc work on any Typst version.
#let divider() = block(width: 100%, above: 1.1em, below: 1.1em, sticky: true,
  align(center, text(tracking: .6em)[\*\*\*]))

// True on pages before the first chapter opens.
#let in-front(page) = query(heading.where(level: 1)).all(h => h.location().page() > page)

#let book(
  title: "未命名",
  subtitle: none,
  author: "",
  trim: (130mm, 184mm),          // width, height (正 32 开 by default)
  // Inside margin grows with page count. 0.75in covers print-on-demand minimums up to about 700 pages.
  margin: (inside: 0.75in, outside: 0.6in, top: 0.75in, bottom: 0.7in),
  bleed: none,                   // for art that runs off the page: (outside: 0.125in, y: 0.125in)
  chapter-start: "any",          // "any" or "recto" (right-hand page); the first chapter is always recto
  heads: "author-title",         // verso/recto running heads: "author-title", "title-chapter" or none
  font: serif,
  size: 11.5pt,
  leading: .78em,                // looser than the Latin default, which is too tight for Chinese
  justify: true,                 // false (ragged right) for early readers and chapter books
  copyright: auto,               // text for the copyright page; none to leave it out
  dedication: none,
  contents: false,               // a contents page; usual for non-fiction, rare for novels
  language: "zh",
  region: "CN",
  technical: false,              // code-block, inline-code and table treatment for technical books
  body,
) = {
  set document(title: title, author: author)
  let page-args = (width: trim.at(0), height: trim.at(1), binding: left, margin: margin)
  if bleed != none { page-args.insert("bleed", bleed) }
  let opener(page) = query(heading.where(level: 1)).any(h => h.location().page() == page)
  set page(..page-args,
    header: context {
      let page = here().page()
      if in-front(page) or opener(page) or heads == none { return none }
      let previous = query(selector(heading.where(level: 1)).before(here()))
      let chapter = if previous.len() > 0 { previous.last().body } else { [] }
      set text(size: .8em, tracking: .06em)
      if calc.even(page) {
        align(center, if heads == "author-title" { author } else { title })
      } else {
        align(center, if heads == "author-title" { title } else { chapter })
      }
    },
    footer: context {
      if in-front(here().page()) { return none }
      set text(size: .85em)
      align(center, counter(page).display("1"))
    })
  // Blank pages left by a recto chapter start carry no running head or folio.
  show pagebreak.where(to: "odd"): set page(header: none, footer: none)
  set text(font: font, size: size, lang: language, region: region, hyphenate: false, overhang: false,
    costs: (widow: 100%, orphan: 100%, runt: 100%))
  set par(justify: justify, leading: leading, spacing: leading,
    first-line-indent: (amount: 2em, all: true))
  show heading: it => {
    if it.level == 1 {
      // The first chapter starts the main matter on a recto page, numbered 1.
      context {
        let first = query(heading.where(level: 1)).first().location() == it.location()
        pagebreak(to: if first or chapter-start == "recto" { "odd" } else { none }, weak: true)
        if first { counter(page).update(1) }
      }
      context [#metadata((page: here().page(), level: 1, title: plain(it.body), profile: "trade",
        height: page.height / 1pt, top: margin.top / 1pt, bottom: margin.bottom / 1pt))<bw-topic>]
      v(trim.at(1) * .18)   // chapter sink
      block(width: 100%, below: 2.2em, sticky: true,
        align(center, text(size: 1.6em, weight: "bold", it.body)))
    } else {
      block(above: 1.6em, below: .9em, sticky: true, text(size: 1.05em, weight: "bold", it.body))
    }
  }
  show figure.caption: set text(size: .85em)
  if technical {
    show raw.where(block: true): it => block(width: 100%, fill: luma(245), inset: 7pt, radius: 2pt,
      breakable: true, text(size: .86em, it))
    show raw.where(block: false): set text(size: .9em)
    show table: set text(size: .88em)
  }

  // Title page.
  page(header: none, footer: none)[
    #nofill()
    #v(trim.at(1) * .22)
    #align(center)[
      #text(size: 2.2em, title)
      #if subtitle != none { v(.6em); text(size: 1.2em, subtitle) }
      #v(2.5em)
      #text(size: 1.2em, author)
    ]
  ]
  // Copyright page on the back of the title page.
  page(header: none, footer: none)[
    #nofill()
    #set text(size: .8em)
    #set par(justify: false, first-line-indent: 0pt)
    #align(bottom, if copyright == auto [© #datetime.today().year() #author. 保留所有权利。]
      else if copyright != none { copyright })
  ]
  if dedication != none {
    page(header: none, footer: none)[
      #nofill()
      #v(trim.at(1) * .25)
      #align(center, emph(dedication))
    ]
  }
  if contents {
    pagebreak(to: "odd", weak: true)
    nofill()
    align(center, text(size: 1.4em)[目录])
    v(1.5em)
    outline(title: none, depth: 1)
  }
  body
}
