---
name: design-guidelines
description: "Use to design or review screens, forms, navigation, slides, and print layouts for hierarchy, spacing, typography, color, labels, and usability."
---

# Design guidelines

Make the piece look organized, and make the next action obvious. This file is the working set; open a reference from the index only for the topic you are changing.

The user's request, the product's design system, and any accessibility requirement they name take precedence over this skill. For developer-documentation voice, follow `docs-style`; use this skill to judge layout and whether the words need to be there.

## Visual organization vs. screen usability

Focus on **visual organization** when composing a page, slide, poster, flyer, or messy screen, and on **usability** when someone must operate a website, app, form, or navigation.

On an interface, make the action clear first, then make that structure visible: proximity shows what belongs together, alignment connects elements, repetition shows separated items are the same kind of thing, and contrast shows what matters most. If a small visual inconsistency makes a screen much clearer, choose clarity; once a visual pattern is established, break it only on purpose and strongly enough to look intentional.

## Core principles

**Visual organization:**
1. **Proximity.** Group related items so they read as one unit; space separates unrelated items.
2. **Alignment.** Place every element so it shares an edge or axis with another element.
3. **Repetition.** Repeat a visible element (type, color, rule, spacing, or mark) so the parts feel like one piece.
4. **Contrast.** If two elements are not the same, make them clearly different; the strongest element is seen first.

**Screen usability:**
1. **Self-evident.** A glance should answer what this is and what to do; otherwise make it self-explanatory with minimal text.
2. **Real use.** People scan, pick the first reasonable option, and muddle through—design for that behavior.
3. **Mindless choices.** A few obvious steps beat one step requiring thought; use familiar conventions unless a replacement explains itself immediately.
4. **Fewer words.** Remove words that do not help the task; instructions are a last resort.
5. **Watch people try.** Settle usability debates by watching a few people attempt real tasks.

## Quick review

Check the artifact the user will actually see. Mark each item pass, fail, or not applicable; for every fail, open the matching reference in the index and revise the design. When the user asked only for a review, report each fail with its location and a suggested change instead of revising.

**Layout**
- Related items sit together; each heading sits closer to the content it names than to the block above it.
- Squinting yields a few visual groups rather than a field of equal gaps.
- Every element lines up with another element, and one alignment dominates.
- A repeated type style, color, spacing, or mark ties sections together.
- Differences in size, weight, or color are obvious; the loudest element is the one meant to be seen first.
- Body text is readable, with clear lightness contrast between text and background even under palette constraints.

**Use**
- A newcomer can tell what this is and what to do next without puzzling over names or controls.
- Clickable things look clickable, and labels state what controls do.
- Importance, grouping, and nesting are visible at a glance.
- Familiar conventions are followed, or any new pattern explains itself.
- Choices are unambiguous, with a brief hint right at the moment of any genuinely hard choice.
- Every remaining label or instruction helps someone identify a control, complete a task, or understand its consequences.
- Deep pages expose the site identifier, page name, main sections, local options, current location, and search; entry screens answer what this is, what you can do here, and why to stay.
- The primary task works from the keyboard with visible field labels in place. Alt text matches image purpose: the action for a functional image, a longer equivalent for a chart or diagram, and empty `alt=""` for decoration or text already nearby. Open [references/goodwill-and-access.md](references/goodwill-and-access.md) before writing those alternatives.

Stop when every applicable item passes, or when a remaining miss names a narrow constraint and what is still provided—constraints never drop keyboard operation, field labels, text lightness contrast, or purpose-based alt text. Settle taste disagreements with the small task test in [references/usability-testing.md](references/usability-testing.md) rather than extra visual variants.

## Index

| Open this file when | File |
| :--- | :--- |
| Related items look scattered, or unrelated items look glued together | [references/proximity.md](references/proximity.md) |
| Edges feel accidental, or several alignments compete | [references/alignment.md](references/alignment.md) |
| Pages or sections look unrelated, or a motif is repeated until it dominates | [references/repetition.md](references/repetition.md) |
| The page feels flat, or two elements almost match | [references/contrast.md](references/contrast.md) |
| Typefaces, caps, punctuation, or type hierarchy are in question | [references/typography.md](references/typography.md) |
| A palette, tint, or print-versus-screen color choice is in question | [references/color.md](references/color.md) |
| Names, controls, or the purpose of the screen make people pause | [references/self-evident-pages.md](references/self-evident-pages.md) |
| The layout assumes people will read everything and compare every option | [references/scanning-and-satisficing.md](references/scanning-and-satisficing.md) |
| Importance, grouping, or nesting is hard to see while scanning | [references/visual-hierarchy.md](references/visual-hierarchy.md) |
| A control reinvents a familiar pattern, or a choice requires thought | [references/conventions-and-choices.md](references/conventions-and-choices.md) |
| Navigation, page titles, search, or the entry screen is in question | [references/navigation.md](references/navigation.md) |
| Intro copy, instructions, or labels are longer than the task | [references/omit-needless-words.md](references/omit-needless-words.md) |
| The team is debating usability, or you need to plan a test | [references/usability-testing.md](references/usability-testing.md) |
| The design hides information, asks for too much, or ignores access | [references/goodwill-and-access.md](references/goodwill-and-access.md) |
