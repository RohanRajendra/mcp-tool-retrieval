# Slides

`presentation.pptx` is built by `build_deck.js` (pptxgenjs). Edit the script and rebuild; edits made by hand in PowerPoint are lost on rebuild.

## Slides and notes
9 slides. Each has a notes file (script, key numbers with sources, answers for questions):
`slide1_title.md`, `slide2_motivation.md`, `slide3_motivation_example.md`, `slide4_setup.md`,
`slide5_setup_example.md`, `slide6_results_wins.md`, `slide7_results_why.md`, `slide8_results_surprises.md`,
`slide9_conclusion.md`.
The scripts are also in each slide's speaker notes.

Figures on slides 6–8 are the original PNGs from `results/figures/`, unedited. Slide 7 crops `single_vs_multistep.png` inside PowerPoint only.

## Theme
- 16:9 (13.33 × 7.5 in), soft off-white background `#F7F3EC`
- Text `#1F2933`, muted gray `#6B7280`, one accent: dark brown `#6B4226`
- Titles: Montserrat Bold. Body: Lato. Both must be installed on the machine that shows the deck, or PowerPoint swaps in another font.

## Presenter name
Set `PRESENTER` near the top of `build_deck.js`, then rebuild.

## Rebuild
Needs Node and `pptxgenjs` (npm), plus the pptx skill folder for `apply_theme.js`.

```bash
mkdir -p ~/deck-deps && cd ~/deck-deps && npm init -y && npm install pptxgenjs
```

```bash
NODE_PATH=~/deck-deps/node_modules PPTX_SKILL_DIR="<path to the pptx skill>" node docs/slides/build_deck.js
```

## Checking (optional)
The skill's `scripts/office/validate.py` needs `python-pptx`, `lxml`, `defusedxml` (pip). To render with LibreOffice so it finds Lato and Montserrat, point `FONTCONFIG_FILE` at a fonts.conf that lists `~/Library/Fonts`.
