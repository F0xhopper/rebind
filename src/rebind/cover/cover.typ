// The house cover. Everything it prints comes in through sys.inputs, so no book text is ever run as code.
#let d = json(bytes(sys.inputs.d))
#let W = 1600pt
#let H = 2560pt
#let ink = rgb(d.ink)
#let accent = rgb(d.accent)
#set page(width: W, height: H, margin: 0pt, fill: rgb(d.paper))
#set text(font: ("EB Garamond", "Noto Serif"), fill: ink, lang: d.lang, hyphenate: false, number-type: "old-style")
#let fit(content, sizes, w, h, lead) = context {
  let out = none
  for s in sizes {
    let b = box(width: w, { set text(size: s * 1pt); set par(leading: lead); set align(center); content })
    let word = calc.max(..content.split(" ").map(x => measure(text(size: s * 1pt, x)).width))
    if word <= w and measure(b).height <= h { out = b; break }
  }
  if out == none { panic("does not fit") }
  out
}
#place(dx: 84pt, dy: 84pt, rect(width: W - 168pt, height: H - 168pt, stroke: 7pt + accent))
#place(dx: 106pt, dy: 106pt, rect(width: W - 212pt, height: H - 212pt, stroke: 2pt + accent))
#place(top + center, dy: 400pt, block(width: 1200pt, {
  set align(center)
  fit(d.title, range(236, 76, step: -6), 1200pt, 980pt, 0.36em)
  if d.subtitle != "" {
    v(120pt, weak: false)
    emph(fit(d.subtitle, range(84, 50, step: -4), 1040pt, 260pt, 0.4em))
  }
}))
#place(top + center, dy: 1690pt, line(length: 220pt, stroke: 5pt + accent))
#if d.author != "" { place(top + center, dy: 1780pt, fit(d.author, range(112, 56, step: -4), 1200pt, 280pt, 0.4em)) }
#if d.foot != "" { place(top + center, dy: 2270pt, text(size: 66pt, fill: accent, d.foot)) }
