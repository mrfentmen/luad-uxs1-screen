# Author details

One place to fill in. Nothing here is invented: every field is blank or marked
`TODO`, and the two files that need the values say where they come from.

## Fill this in

    Name:            TODO
    Affiliation:     TODO
    Email:           TODO
    ORCID:           TODO (optional but expected on arXiv)
    Contributions:   TODO (e.g. "designed the study, ran the docking, wrote the code")
    Funding:         TODO or "none"
    Competing interests: TODO or "none"
    Acknowledgements:    TODO or "none"

## Where these values go

| field | goes into |
|---|---|
| Name, Affiliation, Email | `arxiv/metadata.txt`, and the `\author{}` line of `arxiv/luad-uxs1-screen.tex` |
| ORCID | `arxiv/metadata.txt` comments |
| Contributions, Funding, Competing interests, Acknowledgements | a short section at the end of `MANUSCRIPT.md`, before References |

## Rule

If you do not want your name on a document that reports its own errors, do not
submit it. The corrections are the point; the author is the person who stands
behind them.

## What is deliberately absent

- No institution is guessed. The repository has no affiliation anywhere, and a
  plausible-looking one would be a fabrication.
- No second author is listed. Adding one requires their consent, which this
  repository cannot contain.
- No email is generated. `email-nidetzky.txt` is a letter to a stranger, not a
  contact address for the author.
