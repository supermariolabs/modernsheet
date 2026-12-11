"""The app's colours (SPEC §8.2, "Colori"): one shade per hue for marks, icons and text, and a background of the same hue
(the hue at low opacity, so that it is a light tint on the light theme and a dark one on the dark theme), so that whatever
stands side by side matches. The hues are those of the section boxes of the sheet (layout.SECTION_PALETTE): the app and
its pages look like one thing. The inks read on both themes (>= 3:1 on white and on the dark surface); the primary and
the error colour of the dark theme are lighter (*_ON_DARK). Greys come from the theme (ON_SURFACE_VARIANT, OUTLINE…),
never fixed; the sheets stay on white paper; the dark source editor has its own colours."""

# the scheme (dalla 0.99): Dark Teal #114B5F, Teal #028090, Frosted Mint #E4FDE1, Baltic Blue #456990, Bubblegum Pink #F45B69
BLUE = "#114B5F"          # Dark Teal — the app's colour: primary, selection, links, song cards
RED = "#F45B69"           # Bubblegum Pink — errors, deletions, songs not found, the report button, drafts
AMBER = "#F49F0A"         # warnings, folders, changes not saved, the MIDI button waiting (Mario, 0.100.2)
GREEN = "#2F8F5B"         # saved/to save, songs of words and chords, success
TEAL = "#028090"          # Teal — setlists; chords being written in the note editor
VIOLET = "#456990"        # Baltic Blue — the Examples folder; irregular groups in the note editor
BLUE_ON_DARK = "#6FB8CC"  # the dark theme's primary and error colours
RED_ON_DARK = "#F7848F"


# backgrounds are always grey (Mario, 0.99.1): the theme's ink at low opacity, a light grey on the light theme and a dark
# one on the dark theme; the hues stay for icons, text, buttons and card headers
GREY_BG = "onsurface,0.06"
GREY_LIGHT = "#E6E8EB"     # the secondary buttons (Material's secondary container), light and dark theme
GREY_DARK = "#3A3D42"
# greys that are not backgrounds (borders, separators, dimmed text and icons, the letters of the index): darker than
# Material's own on the light theme, lighter on the dark one, so that they never vanish into the background (0.99.2)
LINE_LIGHT, LINE_SOFT_LIGHT = "#5F646C", "#9DA2AA"     # outline, outline_variant
LINE_DARK, LINE_SOFT_DARK = "#A3A9B1", "#6A7078"
BLUE_BG = RED_BG = AMBER_BG = GREEN_BG = TEAL_BG = VIOLET_BG = GREY_BG
