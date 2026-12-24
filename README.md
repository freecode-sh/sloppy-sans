# Sloppy Sans

A font that keeps writing after you do. A tiny language model is compiled into OpenType substitution rules, so
the text shaper itself does the generating. There's no JavaScript. Changing the font is the whole install.

**Try it:** [freecode.sh/sloppy-sans](https://freecode.sh/sloppy-sans)

- `SloppySans.ttf` / `SloppySans.woff2`: the font (161 KB as woff2, model included).
- `demo.html`: open it in a browser and type.
- The slop is only drawn. The document still contains just what you typed.
- It writes two slop words per typed character, for the first 40 characters of a line. The `MORE` axis (0-240) adds
  extra words, and animating it in CSS makes the font keep writing on its own:

```css
@font-face { font-family: "Sloppy Sans"; src: url(SloppySans.woff2) }
p { font-family: "Sloppy Sans"; animation: more 90s linear forwards }
@keyframes more { from { font-variation-settings: "MORE" 0 } to { font-variation-settings: "MORE" 240 } }
```

## How it works

1. **Reader**: a letter-level recurrent neural net with 11 on/off memory neurons guesses the topic of each finished word.
   Eleven on/off neurons can only hold so many memories, so each one it uses (1,325) becomes one substitution rule.
2. **Writer**: a Markov chain with 2,451 states picks the next word. Each state remembers the topic and its place in a
   line, and becomes one rule too. The dice are seeded by a hash of your last finished word.
3. Rules run left to right and see what earlier rules wrote, which is what lets a font remember anything.
4. Lines sit in one shuffled circle per topic, and the next is drawn from the few ahead, so none comes straight back.
   Where two lines share words, the dice sometimes hop between them: "Breakfast isn't a drink."
5. `@` in the text is a copy token: the font pastes in the last word you typed.
6. GPOS chains the slop off your last letter and wraps lines, with zero width, so the caret stays put.

The 288 lines it draws from are synthetic, written by a large language model, and live in `corpus.py`. Swap in your own
and rebuild.

## Rebuild

Needs Python and Inter's variable TTF, saved here as `Inter.ttf`.

```sh
pip install -r requirements.txt
curl -o Inter.ttf 'https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf'
python train.py 11 50 reader.pt          # optional: only needed if you change the topics or their keywords
python build.py Inter.ttf SloppySans.ttf
python check.py SloppySans.ttf           # the font's output must equal the plain-Python model's
```

## Limits

- One line at a time: every wrapped or new line looks like the end of the text, so each line grows its own slop.
- Slop takes no layout space and draws over whatever is below it.
- Needs an app that applies contextual substitutions. Checked in Chrome and macOS native text.

## Credits and license

Inspired by [Slop Sans](https://x.com/michael_chomsky/status/2135554079753711864), a font that detects slop. This one
is a separate project that makes it.

The code is under the [MIT License](LICENSE). The font files are built from [Inter](https://github.com/rsms/inter) and
are under the [SIL Open Font License 1.1](OFL.txt).
