# Receive path

The receive path carries the head's signal to the acquisition board. This is how it was built on our bench: a
relay board on an ElectroCookie solderable breadboard, then ADI's EVAL-INAMP-82RZ with an AD8429 in-amp, then an
RC anti-alias filter into the acquisition board's bus pin 9.

| File | What it is |
|---|---|
| [amp_module_build.md](amp_module_build.md) | Start here: the parts, the amplifier setup, the RC, the expected performance and the bench checks |
| [amp_module_digikey.csv](amp_module_digikey.csv) | Digi-Key order file for the whole receive path (19 lines) |
| [relay_board_perfboard/README.md](relay_board_perfboard/README.md) | The relay board on the ElectroCookie board: hole-by-hole layout, build order, checks, and every external wire (section 5) |
| [relay_board_perfboard/electrocookie_top.svg](relay_board_perfboard/electrocookie_top.svg) | Layout, parts side |
| [relay_board_perfboard/electrocookie_bottom.svg](relay_board_perfboard/electrocookie_bottom.svg) | Layout, solder side (mirrored) |
| [relay_board_schematic/](relay_board_schematic/) | The relay board's circuit: the KiCad schematic and a PDF of it |

The relay board's circuit was first drawn for a two-layer PCB. That PCB was never ordered or built, so its layout
and gerbers are not in this repository, although the build documents still mention it (`relay_board/README.md`).
The schematic in `relay_board_schematic/` comes from that PCB project. It is the same circuit as the ElectroCookie
build; its mounting holes H1 to H4 belong to the PCB only.
