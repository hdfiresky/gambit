# art

Generated pixel art for **Gambit**, an isometric chess game.

`assets/` is what Godot loads. This folder is the tooling. Base canvas is
**960x540**, nearest filtering, world density 1x.

- `python art/build.py` rebuilds every lane.
- `python art/build.py pieces_a` rebuilds one lane.
- `python art/build.py king` rebuilds every registered name containing "king".
- Validate: `python -m artkit check assets/<lane>/*.png` (add `--strict` to fail warnings).
- Preview: `python -m artkit preview <png> --contact art/preview/<lane>_contact.png --contact-scale 4`
- Per-frame review: add `--frame 72x104 --frame-scale 3` for pieces.

## Lanes (never write another lane's files)

| lane | module | outputs |
| --- | --- | --- |
| pieces_a | `art/lanes/pieces_a.py` | `assets/pieces/` pawn, rook, knight (both courts) |
| pieces_b | `art/lanes/pieces_b.py` | `assets/pieces/` bishop, queen, king (both courts) |
| board | `art/lanes/board.py` | `assets/board/` iso tiles, frame, room, highlights, props |
| ui | `art/lanes/ui.py` | `assets/ui/` logo, panels, buttons, icons, fx, cards |

Shared and read-only: `art/palette.py`, `art/lib/piecekit.py`,
`art/registry.py`, `art/build.py`, `art/README.md`. If a shared file needs a
change, report it instead of editing.

Palette source of truth: `art/palette.py`. Import `SIDES["w"]` / `SIDES["b"]`
for piece colours and `side_of(side)`. Warm ink outlines, light from the upper
left, one 1px keyline.

## Pieces

Canvas **72x104**, feet at y=96, anchor `(36, 98)`, 8 columns, transparent
margin at least 2px on every side. `build_piece` emits, in this order:

| tag | frames | ms | loop |
| --- | --- | --- | --- |
| idle | 4 | 170 | yes |
| move | 6 | 70 | yes |
| spawn | 5 | 85 | once |
| attack_n / ne / e / se / s / sw / w / nw | 4 each | 65 | once |
| die | 7 | 85 | once |

Write `draw(a: Art, pose: Pose)` and call
`build_piece("rook_w", draw, side="w")`. The kit computes pose.bob/dx/dy/lean/
swing/crouch/flash/alpha and applies the keyline and fades. See the pawn in
`lanes/pieces_a.py` as the style anchor and `art/preview/pawn_final.png`.

Each kind must read at 1x by silhouette alone (crest, weapon, shield, crown):

- pawn: round shield + short sword + single plumecurve (reference)
- rook: crenellated tower helm, tower shield, warhammer, squat and wide
- knight: horse-head crest helm, lance, flowing cape, tallest after queen
- bishop: tall mitred hat, long robe, orb-topped staff, no shield
- queen: tall pointed crown, flowing gown, sceptre, long hair
- king: broad cross-crowned helm, cape, great sword, beard

Ivory is bone plate + crimson cloth + gold trim. Obsidian is violet-black plate
+ indigo cloth + silver/violet trim with ember eyes. Both keep the same ink.

Attack frames must visibly lunge and swing toward the direction: move the
weapon arm and shield, add an `fx` crescent/spark. Death uses flash, cracks,
shards and fade. Spawn rises from the ground.

## Board (isometric)

Diamond top-down projection, 2:1 tiles. `tile_light.png` and `tile_dark.png`
are **72x44**: top diamond (36,0)-(72,18)-(36,36)-(0,18), with lower edges
extruded 6px down to a max y of 42 for the slab side. Place by diamond centre
`(36, 18)`. The top face should carry readable stone/marble detail; the side
faces are darker and wider than a hairline.

`board_frame.png` is **640x352**: a carved dais containing the 576x288 play
diamond whose top corner is at `(320, 16)`, right `(608,160)`, bottom
`(320, 304)`, left `(32,160)`. Rim 24-32px with gold inlay and a 16-24px
thickness under the lower edges. Transparent outside the dais.

Highlights are **72x36** diamonds (same projection): `sel.png`,
`move.png` (small rune/dot), `capture.png` (ring/corners), `last_move.png`
(soft tint), `check.png` (hot red pulse frame set, 4 frames 72x36).

`bg_room.png` **960x540**: the hall behind the board - deep violet-dark stone,
two or more light sources, banners, arches, floor. Leave the centre calm and
dark enough for ivory pieces to read. `vignette.png` **960x540** transparent
centre, darkened corners. Board sits at x 0..640, HUD occupies x 648..944.

Props (optional but wanted): `prop_candle.png` 24x48, `prop_banner_w.png` /
`prop_banner_b.png` 32x96, all transparent.

## UI

- `logo.png` 480x160, transparent, reads at half size.
- `panel.png` 48x48 nine-slice (`meta={"nine_slice": {...}}`, 12px corners).
- `button.png` / `button_hover.png` / `button_pressed.png` 32x32 nine-slice.
- `card_promotion.png` 96x120 frame (empty centre).
- Icons 24x24 transparent: `icon_undo`, `icon_restart`, `icon_home`,
  `icon_sound_on`, `icon_sound_off`, `icon_crown_w`, `icon_crown_b`,
  `icon_swords`, `icon_check`, `icon_clock`.
- FX sheets (assets/ui/fx): `fx_capture.png` 8 frames 48x48, `fx_spark.png`
  6 frames 16x16, `fx_check.png` 6 frames 96x96, `fx_dust.png` 8 frames 32x16,
  `fx_glow.png` 64x64 single.
- Title crest: `crest.png` 96x96.

All UI text is drawn at runtime with a bitmap font, so do not bake words into
art except the logo.

## Definition of done

1. `python art/build.py <lane>` succeeds and writes PNG + JSON + `.tres`.
2. Contact sheet and per-frame review inspected at 4x on a dark ground.
3. `artkit check` has no errors; warnings must be explainable (animation fades,
   deliberate single-pixel sparks).
4. Silhouette reads, value reads in greyscale, no orphan specks, one keyline
   colour, anchor correct, no canvas-edge clipping.
