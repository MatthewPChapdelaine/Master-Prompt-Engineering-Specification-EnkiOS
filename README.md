# Master-Prompt-Engineering-Specification-EnkiOS

This repository contains the source specification and implementation work for
the EnkiOS SUMSCII autonomous Linux distribution project.

- Source specification: [enkios_agentic_prompt_engineering_specification.md](enkios_agentic_prompt_engineering_specification.md)
- Encoding table: [spec/sumscii_table.json](spec/sumscii_table.json)
- C constants and macros: [include/sumscii.h](include/sumscii.h)
- PSF2 console font: [fonts/sumscii-8x16.psf](fonts/sumscii-8x16.psf)
- Console keymap: [keymaps/sumscii.map](keymaps/sumscii.map)

## Phase 1

Generate the SUMSCII-8 specification artifacts:

```sh
make spec
```

Verify all 256 code points and binary assets:

```sh
make test
```
