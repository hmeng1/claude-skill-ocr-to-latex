---
name: ocr-to-latex
description: >
  Convert a scanned/image-based PDF to a clean, no-color LaTeX PDF
  using Tesseract OCR for text extraction, amsthm for theorem environments.
  Optimized for math/science lecture notes and textbook pages.
  Use whenever the user wants to convert a PDF, OCR a document, extract text
  from a scanned PDF, or create LaTeX from a PDF/image. Triggers for phrases
  like "convert this PDF to LaTeX", "OCR this textbook page", "extract text
  from this scan", or "turn this PDF into notes".
---

# OCR-to-LaTeX Conversion

Convert a scanned/image-based PDF to a professionally typeset LaTeX PDF
using Tesseract OCR. Produces clean, no-color lecture notes suitable for
textbook pages and math-heavy documents.

**LaTeX formatting conventions** (transpose `^{\prime}`, superscript `^{\ast}`,
inline lists `enumerate*`, braced subscripts, `\coloneq` for `:=`) should
be followed throughout.
If the project has a CLAUDE.md or memory with formatting rules, apply those.

## Prerequisites

```bash
pip install pytesseract pillow pymupdf   # pymupdf only for page-to-image rendering
```

You'll also need Tesseract installed on the system:
- **Windows**: install from https://github.com/UB-Mannheim/tesseract/wiki
- **macOS**: `brew install tesseract`
- **Linux**: `apt install tesseract-ocr tesseract-ocr-eng`

## Workflow

### Step 0: Set up the style file

This skill bundles a canonical `noteStyle.sty` that provides A5 logical pages,
2-on-1 imposition, amsthm theorem environments, fancyhdr headers/footers, and
blackboard-bold math shorthands (`\R`, `\N`, `\Z`, `\Q`, `\C`).

**On first use in a project**, copy the style file into place:

```bash
cp ~/.claude/skills/ocr-to-latex/assets/noteStyle.sty ./
```

If the project already has its own `noteStyle.sty` or equivalent style file,
use that instead — the bundled copy is a sensible default, not a requirement.

### Step 1: Extract text via OCR

**Always use Tesseract OCR.** Modern OCR PDFs (scanned documents, textbook
pages) contain no extractable text — rendering each page to an image and
running Tesseract is the reliable path. Use the bundled script:

```bash
python ~/.claude/skills/ocr-to-latex/scripts/ocr_extract.py input.pdf
```

This renders each page at 300 DPI, runs Tesseract, and prints page-delimited
text to stdout. The script handles the fitz → PIL → Tesseract pipeline
automatically.

**Tesseract PATH on Windows:** Tesseract may be installed (e.g., at
`C:\Program Files\Tesseract-OCR\tesseract.exe`) but not on the shell `PATH`.
Check with `tesseract --version`; if not found, prepend it:
```bash
export PATH="/c/Program Files/Tesseract-OCR:$PATH"
```
Alternatively, use `pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'` in Python scripts.

For math-heavy pages where the default output is garbled, re-run with:

```bash
python ~/.claude/skills/ocr-to-latex/scripts/ocr_extract.py input.pdf --psm 6
```

PSM 6 treats the page as a uniform block of text and often produces better
results for dense math layouts.

**Two-page-spread PDFs:** Scanned textbooks often have one physical PDF page
containing two logical pages side by side (a two-page spread). The OCR output
will mix content from both logical pages, making it hard to parse. For these:
split each rendered page image into left and right halves, then OCR each half
separately:

```python
import fitz, io
from PIL import Image
import pytesseract

doc = fitz.open('input.pdf')
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = Image.open(io.BytesIO(pix.tobytes('png')))
w, h = img.size
half_w = w // 2

left_text = pytesseract.image_to_string(img.crop((0, 0, half_w, h)))
right_text = pytesseract.image_to_string(img.crop((half_w, 0, w, h)))
# left_text → one logical page, right_text → the next
```

The output looks like:
```
=== Page 1 ===
[OCR text for page 1]
=== Page 2 ===
[OCR text for page 2]
```

Read the output carefully — Tesseract will misread some math symbols
(`\int` as `f`, Greek letters as Latin lookalikes, subscripts as regular
text). You'll correct these when writing the LaTeX body. When you can't
visually verify the PDF (image viewer unavailable), use domain knowledge
of the subject matter (textbook title, equation numbering context) to
reconstruct the correct math.

### Step 2: Identify document structure

From the OCR output, determine:
- **Chapter number and title** — e.g., Chapter XV (15)
- **Section numbers and titles** — e.g., "15.1", "15.2", etc.
- **Page number format** — e.g., "XV-45" (chapter-prefixed Roman), or plain numbers
- **Equation numbers** — e.g., "(15.59)", "(15.60)" — note the starting value
- **Theorem/lemma/definition environments** — note numbering style (per-section vs. continuous)
- **Header/footer content** — section titles in running heads, page numbers
- **Figures, algorithms, tables** — note their placement and captions

### Step 3: Set up counters

Match the source document's numbering:

```latex
\setcounter{chapter}{14}                       % so \chapter produces Chapter XV
\setcounter{section}{7}                        % next \section = 15.8
\renewcommand{\theequation}{15.\arabic{equation}}
\setcounter{equation}{58}                      % first numbered = 15.59
```

### Step 4: Build the document

#### 4a. Style file

The bundled `noteStyle.sty` provides:
- **A5 logical pages**, 0.45in/0.7in margins, letterpaper physical
- **2-on-1 imposition** via `pgfpages` — A5 logical pages laid out 2-up on landscape letter
- `amsmath, amssymb, amsthm, mathtools` for math
- `amsthm` theorem environments (no tcolorbox) — plain, definition, and remark styles
- `fancyhdr` with `\scriptsize` header (section title via `\rightmark`), `\small` footer (chapter-prefixed page number)
- `\headrulewidth 0.4pt` (thin header rule)
- Section `\titleformat` with empty `[]` (no underline under section headings)
- Custom chapter headings: 4pt thick rules, giant chapter number, uppercase title
- Custom `\maketitle` page with thick rule separator
- `\R`, `\N`, `\Z`, `\Q`, `\C` math shorthands for blackboard bold
- `\abs`, `\norm`, `\floor`, `\ceil` paired delimiters via `\DeclarePairedDelimiter`
- List spacing: `topsep=8pt`, `itemsep=0pt`, `parsep=4pt`
- Enumerate labels: level 1 = (roman), level 2 = (alph)
- No `xcolor`, no `hyperref`

Read the actual style file to confirm current settings before writing the preamble.

#### 4b. Create preamble.tex

```latex
\documentclass[11pt,letterpaper,twoside]{book}
\usepackage{noteStyle}
```

Add additional packages only if the source document requires them:
- `\usepackage{newtxtext}` — if the original uses a Times-like font
- `\usepackage{cleveref}` — if the original uses `\cref`
- `\usepackage[backend=biber, style=alphabetic]{biblatex}` — if there's a bibliography
- `\usepackage[boxed]{algorithm2e}` — if there are algorithms
- `\usepackage{graphicx}` — if there are figures

Declare math operators from the source ONLY if not already in noteStyle.sty.
**Check the style file first** — the bundled `noteStyle.sty` already defines:
`\MSE`, `\mse`, `\cov`, `\diag`, `\argmax`, `\argmin`, `\var`, `\tr`, `\rank`.
Re-declaring any of these will produce `Command already defined` errors.
Only add operators the source uses that aren't already covered:
```latex
% Only if NOT already in noteStyle.sty:
% \DeclareMathOperator{\MSE}{MSE}      % already in noteStyle.sty — skip
% \DeclareMathOperator{\cov}{cov}      % already in noteStyle.sty — skip
\DeclareMathOperator{\KL}{KL}          % example: not in noteStyle.sty
```

#### 4c. Create body.tex

**How to write the file — three methods, in order of reliability:**

**Method 1 (best): Use the Write tool directly.** Write the complete `.tex`
file (preamble + `\begin{document}` + body + `\end{document}`) in one
operation. This avoids all shell escaping and assembly issues. The Write
tool preserves `\\` line breaks correctly in the file.

**Method 2: Write a temporary `.py` script, then run it.** This avoids
heredoc escaping but still requires shell assembly of preamble and body:

```python
# write_body.py — placed in tmp/
body = r'''\chapter[Short title]{Full Title}

\begin{quote}
...epigraph...
\end{quote}

\section{Section One}
...content...
'''

with open('tmp/body.tex', 'w', encoding='utf-8') as f:
    f.write(body)

print('body.tex written')
```

Then: `python tmp/write_body.py`

**Method 3 (avoid): Inline Python heredoc.** `python << 'PYEOF'` followed by
a raw string `r'''...'''`. This is fragile on Windows (CRLF conversion can
corrupt `\\` line breaks) and harder to debug. Only use for very short,
simple content with no `\\` in it.

**JSON escaping note for Write tool:** The Write tool's `content` parameter
is JSON-encoded. In JSON, `\\` represents a single literal `\`. To get
LaTeX `\\` (two backslashes) in the output file, write `\\\\` (four) in
the JSON content. However, the Write tool's transport layer handles this
automatically in most cases — verify a few `\\` sites with `xxd` after
writing to confirm they're `5c5c` (two backslash bytes), not `5c` (one).

**The only caveat:** the raw string delimiter `'''` must not appear
inside the LaTeX content (it almost never does). If it did, use
triple double-quotes `"""` instead.

**Chapter opening:**

```latex
\chapter[Short title for header]{Full Chapter \\ Title}
\begin{quote}
\ldots\ epigraph text \ldots
\hfill --- Author
\end{quote}

Introductory paragraph text...

\paragraph{Main Topics}
\begin{itemize}
  \item Topic one
  \item Topic two
\end{itemize}
```

**Sections — use `\section{}` normally.** It increments the counter and sets
the header mark automatically:

```latex
\section{Section Title}
% body content
```

The only time you need manual counter/mark manipulation is when the source
document hides section titles (prints them only in the running header, not
in the body). In that case use `\stepcounter{section}` + `\markboth` — but
this is rare; default to normal `\section{}`.

**Subsections:**

```latex
\subsection{Subsection Title}
```

Use `\setcounter{subsection}{N}` only when the source starts mid-section
at a subsection other than 1.

**Between sections:** Use `\newpage` only when the source PDF starts each
section on a fresh page. Most textbooks flow continuously — omit `\newpage`.

**Equation environments:**
- Single-line unnumbered: `\begin{equation*}` ... `\end{equation*}`
- Multi-line unnumbered: `\begin{align*}` ... `\end{align*}`
- Single numbered equations: `equation`
- Multi-line numbered (each line gets a number): `align`
- Suppress a line's number in `align`: add `\notag` or `\nonumber`
- Sub-formulas grouped by a brace: use `\begin{rcases}` ... `\end{rcases}`
- **Never use `$$` or `\[`/`\]`** — always use named environments (`equation*`, `align*`)

**Theorem environments** (from noteStyle.sty):
- `\begin{theorem}`, `\begin{lemma}`, `\begin{proposition}`, `\begin{corollary}`
- `\begin{definition}`, `\begin{example}`
- `\begin{remark}`, `\begin{notebox}`

**Algorithms** (if source has them):
```latex
\begin{algorithm}[h]
\caption{Algorithm caption.}
\label{alg:my-alg}
\DontPrintSemicolon
\Initialization{ ... }
\For{$k = 1$ \upshape{\text{to}} $N$}{
  \Prediction{ ... }
  \Update{ ... }
}
\AlgoOutput{ ... }
\end{algorithm}
```

**Lists:**
- `\begin{enumerate}[label=(\alph*)]` — letter-labeled enumerate
- `\begin{enumerate*}[label=(\alph*)]` — inline (run-in) enumerate
- `\begin{itemize}` — bullet lists

**Sub/superscripts** — always wrap in `{}`: `x_{k}`, `R_{k}^{z}`, `\chi_{n_{z}+2}^{2}`

**Cross-references:**
- `\label{sec:name}` on sections, `\label{eq:name}` on equations
- `\eqref{eq:name}` for equation references (requires `amsmath`)
- `\cref{sec:name}` for clever lowercase references (if `cleveref` loaded)

**Transpose** — always `^{\prime}`, never `'` shorthand.

**Asterisk superscript** — always `^{\ast}`, never `^{*}` or `^*`.

**Colon equals** — always `\coloneq`, never `:=` in math mode. The `\coloneq` command is provided by `mathtools` (already loaded).

**Math operators** — use the shorthands defined in `noteStyle.sty`: `\cov` instead of `\operatorname{cov}`, `\MSE` instead of `\operatorname{MSE}`, `\mse` instead of `\operatorname{mse}`, `\rank` instead of `\operatorname{rank}`, `\E` instead of `\operatorname{E}` (but only for expectation — see pitfall #18), `\var` instead of `\operatorname{var}`, `\diag` instead of `\operatorname{diag}`, `\tr` instead of `\operatorname{tr}`. These produce the same upright-text output but are much shorter to write.

#### 4d. Output naming

The `.tex` file is named after the source PDF:
```bash
cp document.pdf outputs/document.pdf
# produces: outputs/document.tex
```

Create the `outputs/` and `tmp/` directories if they don't exist.

### Step 5: Assemble and compile

**Preferred approach:** If you used the Write tool (Method 1 in §4c) to write
the complete `.tex` file directly, skip assembly — just compile:

```bash
cd outputs
pdflatex -interaction=nonstopmode "document.tex"
pdflatex -interaction=nonstopmode "document.tex"  # second pass for references
```

**If you used Python-script methods** (preamble + body written separately),
assemble with `cat`. This is safe ONLY when preamble and body files were
written by Python scripts (no shell interpretation of their content):

```bash
SRC="document"  # source PDF name without extension
mkdir -p tmp outputs

cat tmp/preamble.tex > "outputs/${SRC}.tex"
printf '\n\\begin{document}\n' >> "outputs/${SRC}.tex"
cat tmp/body.tex >> "outputs/${SRC}.tex"
printf '\n\\end{document}\n' >> "outputs/${SRC}.tex"

cd outputs
pdflatex -interaction=nonstopmode "${SRC}.tex"
pdflatex -interaction=nonstopmode "${SRC}.tex"  # second pass for references
```

**CRITICAL:** Never use `echo` for LaTeX content in the assembly step.
`echo '\begin{document}'` can interpret backslashes depending on the
shell's `xpg_echo` setting — use `printf` instead, or better, use the
Write tool to avoid assembly entirely. After assembly, spot-check a few
`\\` sites with `xxd` to confirm they're `5c5c` (two bytes) not `5c` (one).

If `biblatex` is used, add a `biber` pass between the two `pdflatex` runs.

**Shell directory persistence:** On Windows, the shell working directory
and temp files (`tmp/`, `outputs/`) do NOT persist between turns. At the
start of each turn, verify you're in the project root (`pwd`) and recreate
directories if needed (`mkdir -p tmp outputs`).

## Style defaults

| Setting | Default |
|---|---|
| Document class | `book`, 11pt, letterpaper, twoside |
| Font | Latin Modern (T1); optionally `newtxtext` for Times-like |
| Color | None (no xcolor, no colored headings/rules/links) |
| Page layout | A5 logical, 2-on-1 imposition via pgfpages → landscape letter |
| Theorem style | `amsthm` (not tcolorbox) |
| Title page | Custom `\maketitle` with thick rule, if source has a title page |
| Chapter headings | Custom: 4pt rules, giant number, uppercase title |
| Section headings | `\section{}` (visible in body, sets counter + header mark) |
| Subsection headings | Visible, numbered (e.g., 15.8.3) |
| Header | `\scriptsize` section title (left/right via `\rightmark`), rule 0.4pt |
| Footer | `\small` page number, centered, chapter-prefixed (e.g., XV-\thepage) |
| Equation numbers | Chapter-prefixed: `\renewcommand{\theequation}{15.\arabic{equation}}` |
| Sub/superscripts | Always braced: `x_{k}`, `a^{2}` |
| Transpose notation | `^{\prime}` (never `'` shorthand) |
| Superscript asterisk | `^{\ast}` (never `^{*}` or `^*`) |
| Colon equals | `\coloneq` (never `:=` in math mode) |
| Numbered equations | `equation` or `align`; match original numbering |
| Display equations | `equation*` (single-line), `align*` (multi-line). Never `$$` or `\[`/`\]` |
| Cross-references | `\label` + `\eqref` / `\cref` |
| Hyperref | Omit |

## Common pitfalls

1. **OCR misreads math symbols**: Tesseract often renders integrals as `f`,
   Greek letters as Latin, and subscripts as regular text. Always proofread
   the OCR output against the visual PDF and correct these when writing body.tex.
   When the image viewer is unavailable, use domain knowledge (textbook title,
   equation numbering context, known formulas) to reconstruct correct math.

2. **`\titlerule` inside `\titleformat` optional arg**: Must wrap in braces
   `{\titlerule[0.6pt]}` — the inner `[...]` otherwise closes the outer `[...]`
   prematurely. Prefer removing the rule entirely (empty `[]`).

3. **`\setcounter{subsection}` placement**: Must come AFTER `\section` or
   `\stepcounter{section}` — section commands reset the subsection counter to 0.

4. **Redundant `\stepcounter{section}` or `\markboth`**: Do not add these
   alongside `\section{}` — `\section{}` already increments the counter and
   sets `\rightmark`. Adding `\stepcounter{section}` before `\section{}`
   double-increments. Adding `\markboth` after `\section{}` overwrites the
   mark that `\section{}` just set.

5. **Missing packages on minimal TeX Live**: Check with `kpsewhich`.
   Commonly missing: `tcolorbox`, `multirow`, `setspace`, `bbm`, `cancel`,
   `ulem`, KOMA-Script classes, `libertine`, `newtxmath`.

6. **Font TFM files**: `mathpazo` may fail if Palatino metrics aren't installed.
   Fall back to default Computer Modern / Latin Modern.

7. **pgfpages 2-on-1**: PNG previews correspond to logical pages (pre-pgfpages),
   while the final PDF has physical pages. Verify content with page counting.

8. **Equation counter continuity**: Without `\numberwithin{equation}{section}`,
   the counter runs continuously across sections. Match the original document.

9. **OCR quality checklist**: If Tesseract output is mostly garbled:
   - Try `--psm 6` (uniform text block mode)
   - Check that the PDF isn't encrypted or corrupt
   - For very low-resolution scans (< 150 DPI effective), results will be poor
   - For two-page spreads, split the image into left/right halves (see §1)

10. **Bash heredocs corrupt LaTeX**: Never write `.tex` files with
    `cat > file.tex << 'EOF' ... EOF`. LaTeX backslashes, backticks, single
    quotes, and `$` signs interact with shell escaping — even with a quoted
    delimiter — producing garbled output or `unexpected EOF` errors. Always
    use the Write tool (Method 1) or a Python `.py` script (Method 2).

11. **`echo` corrupts backslashes in assembly**: `echo '\begin{document}'`
    can interpret `\b` and other backslash sequences depending on the shell's
    `xpg_echo` option. Use `printf` instead, or skip assembly entirely by
    writing the complete `.tex` with the Write tool. After assembly, verify
    `\\` sites with `xxd` look for `5c5c` (two bytes) not `5c` (one).

12. **`cat` assembly can strip backslashes**: On Windows with CRLF line
    endings, piping content through `cat > file` can silently drop one
    backslash from `\\`. The Write tool avoids this entirely.

13. **Duplicate `\DeclareMathOperator`**: `noteStyle.sty` already defines
    `\MSE`, `\mse`, `\cov`, `\diag`, `\argmax`, `\argmin`, `\var`, `\tr`, `\rank`.
    Declaring them again in the preamble produces `Command already defined`
    errors. Check the style file before adding operators.

14. **Multi-column `align` with `\label`**: Using multiple `&` alignment
    columns in one `align` line (e.g., `H &= ... & z &= ...`) creates two
    equation numbers on the same line, confusing `\label` placement and
    producing `Multiple \label's` errors. Use `\quad` to separate expressions
    within a single column, or split across separate equation environments.

15. **Shell state loss between turns**: On Windows, the shell working
    directory, environment variables, and temp files do NOT persist between
    turns. Always `pwd` at the start of a turn and `mkdir -p tmp outputs`
    before writing files. Use absolute paths for `python script.py` commands.

16. **Two-page-spread PDFs**: A single physical PDF page often contains two
    textbook pages side by side. The OCR output will interleave content from
    both. Always check whether pages are spreads before OCR — if page numbers
    jump by 2 between physical pages, or if content seems to alternate between
    two streams, split each page image into left/right halves (see §1).

17. **Round-trip verification**: After compiling, visually compare the output
    PDF against the source. Check equation numbering, section breaks, and
    theorem numbering in particular. If the image viewer is unavailable, check
    the log file: `grep -c "Error\|Fatal" outputs/document.log`.

18. **`E` may be a matrix, not expectation**: In state-space and linear-systems
    content, `E` often denotes the **input-output matrix** in equations like
    `y(t) = H(t)x(t) + E(t)u(t)`. Do NOT blindly replace every `E` with `\E`.
    Only use `\E` (expectation operator, `\operatorname{E}`) when the context
    is probability/statistics. For system matrices, plain `E` is correct.
    When in doubt, check: is `E` multiplying a state/input vector? → matrix.
    Is `E` applied to a random variable in brackets? → expectation.
