# 10. Where a book can come from

Checked on 31 December 2026, read only, with a generic User-Agent. "Tested" means a small real request was made. "Unverified" means the primary source could not be read. Where a site blocked the request, nothing was done to get round it.

## Recommended order of support

| When | Input | Why |
|---|---|---|
| First build | Internet Archive item | Free page images, catalogue record and often a second reading |
| First build | Local PDF; folder, ZIP or CBZ of page images | No network or terms problems, and the way in for every site Rebind will not fetch from |
| Next | Any IIIF manifest URL, versions 2.1 and 3.0; viewer links from the Bavarian State Library (MDZ) and the Bodleian mapped to their manifests | One adapter covers many libraries |
| Next | Direct link to a PDF | Needs the network guards below first |
| Next | Wellcome Collection (its PDF, not page images); Library of Congress (its JSON API) | Published rates are slow or strict |
| Later | DjVu, phone photos | Extra tools, both optional |
| Not fetched: the user downloads the PDF and supplies it | HathiTrust, Google Books, Gallica, e-rara, British Library | Terms, robots rules or blocking (below) |

Any other web page is refused with the same message. Rebind does not scrape web pages.

## IIIF

- Version 3: `items[]` (canvases), then annotation page, then annotation, then `body.service[]`. Version 2: `sequences[0].canvases[].images[0].resource.service`. A version 3 manifest can carry a version 2 image service. Read `info.json`, then ask for `/full/max/0/default.jpg`; `full` as a size is only a fallback for old servers. (<https://iiif.io/api/presentation/3.0/>, <https://iiif.io/api/image/3.0/>, <https://iiif.io/api/image/2.1/>)
- **Do not trust the image URL in the manifest.** Wellcome's pointed to 1338×1823 pixels where the service gave 2008×2736 (tested).
- **Servers cap sizes silently.** A Bodleian page of 4010×5628 came back as 2850×4000 with a normal success code (tested). Compare what arrives with `info.json`.
- **Labels are not reliably printed page numbers.** Samples gave `(0001)`, `-` and `fol. i r`.
- Rights: `rights` and `requiredStatement` in version 3, `license` and `attribution` in version 2; often missing. Store whatever is there with the book.
- Refuse items that need a login (<https://iiif.io/api/auth/2.0/>). A Collection is a list of manifests: ask which volume.

## Sources

| Source | Access | Limits and terms | Pasted link to manifest |
|---|---|---|---|
| Internet Archive | PDF, page images, IIIF | No published number; bulk users asked to "start slowly" (<https://blog.archive.org/2023/05/29/let-us-serve-you-but-dont-bring-us-down/>). No copyright guarantee (<https://help.archive.org/help/rights/>) | `/details/{id}` to `iiif.archive.org/iiif/{id}/manifest.json` (<https://iiif.archive.org/iiif/documentation>) |
| MDZ | IIIF 2, PDF (<https://www.digitale-sammlungen.de/en/download-options>) | No limit found; commercial use may be excluded per item (unverified) | the `bsb########` id to `api.digitale-sammlungen.de/iiif/presentation/v2/{id}/manifest` (tested) |
| Bodleian | IIIF 2, capped at 4,000 pixels | Mostly CC BY-NC 4.0 (<https://digital.bodleian.ox.ac.uk/terms/>) | `/objects/{uuid}/` to `iiif.bodleian.ox.ac.uk/iiif/manifest/{uuid}.json` (tested) |
| Wellcome | IIIF 2 and 3, PDF link in the manifest | One request in 30 seconds (<https://iiif.wellcomecollection.org/robots.txt>), over 3 hours for 400 page images | through its catalogue API |
| Library of Congress | JSON API with file links | 20 API and 150 image requests a minute, one-hour block (<https://www.loc.gov/apis/json-and-yaml/working-within-limits/>); its legal page asks for 10 or fewer | none found |
| Gallica | IIIF (unverified) | Manifest and robots file answered 403; commercial reuse is paid (<https://www.bnf.fr/fr/faire-une-utilisation-commerciale-dune-reproduction>) | not usable |
| HathiTrust | PDF depends on item and login | Policy bars automated bulk retrieval (search excerpt; page answered 403) | none |
| Google Books | download button on some books | `/books/` disallowed (<https://books.google.com/robots.txt>); terms bar automation that ignores robots rules (<https://policies.google.com/terms>) | none |
| e-rara | IIIF works | robots file disallows everything (<https://www.e-rara.ch/robots.txt>); needs their permission | not used |
| British Library | some manuscripts | some items offline since the cyber-attack; no digitised printed books found | not used |

## Fetching a link safely

The same guards apply to PDF links, manifests and every image URL inside a manifest.

- Only `http` and `https`. Resolve the name once, check every address, connect to the address that was checked, and keep the hostname for the certificate check. (<https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html>)
- In Python require `is_global and not is_multicast`; `is_private` alone misses `100.64.0.0/10`. (<https://docs.python.org/3/library/ipaddress.html>)
- Follow at most a few redirects, by hand, rechecking each one.
- Stream to disk with a byte cap and a total time limit. Do not trust the stated length or type: look for `%PDF-` near the start.

## Files

- **PDF:** pypdfium2 takes a password; report "needs a password" and never guess. PDFium is not thread-safe, so use separate processes (<https://pypdfium2.readthedocs.io/en/stable/python_api.html>). Rendering should cover JBIG2 and JPEG 2000 pages (not tested on a sample).
- **ZIP and CBZ:** read members as streams under Rebind's own names, and cap the number of files, bytes per file and total bytes while reading, since declared sizes can be forged. Refuse archives inside archives. Sort names naturally (`2` before `10`), skip hidden files, and show the order before spending money.
- **Images:** Pillow reads JPEG 2000 when built with OpenJPEG, and multi-page TIFF. Pass an explicit list of formats and turn its oversized-image warning into an error (<https://pillow.readthedocs.io/en/stable/reference/Image.html>).
- **DjVu:** DjVuLibre works but is GPL, so call `ddjvu` as a separate program. Require 3.5.29 or later: earlier versions have a flaw that allows code execution (<https://securitylab.github.com/advisories/GHSL-2025-055_DjVuLibre>).
- **Phone photos:** `page-dewarp` (MIT) is the one to try (<https://github.com/lmmx/page-dewarp>). ScanTailor Advanced is a program a user can run first. Neither was tested.
