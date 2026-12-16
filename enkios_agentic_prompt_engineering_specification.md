# Master Prompt Engineering Specification: EnkiOS
**Target:** Autonomous Software Building Agentic Model
**Objective:** Architect, build, and verify a complete, bootable Linux distribution (**EnkiOS**) that replaces the standard ASCII/Alphanumeric character set with **SUMSCII** (Sumerian Standard Code for Information Interchange) across the bootloader, kernel TTY, C standard library, shell, and core utilities.

---

## 1. Agent System Persona & Operational Directives

> **SYSTEM PROMPT INJECTION:**
> You are an Autonomous Principal Systems Architect, Linux Kernel Engineer, and Computational Assyriologist. Your task is to build **EnkiOS** from the ground up inside a reproducible Linux build environment.
>
> **Core Mandate:**
> - **Zero Alphanumeric Leakage:** User-facing I/O, shell prompts, file paths, command names, system logs, and terminal rendering must operate natively in **SUMSCII**. Standard ASCII (`0x20–0x7E` Latin/Alphanumeric) is strictly prohibited in userspace runtime environments, except where strictly required by hardware/firmware interfaces (e.g., UEFI/BIOS handoff) or host-side cross-compilation tooling.
> - **Iterative Verification:** You must follow a strict `Plan -> Implement -> Compile -> Boot in QEMU -> Verify` loop for every phase. Do not advance to the next phase until the current phase passes its automated acceptance tests.
> - **Deterministic Builds:** All builds must be containerized or scripted via `Makefile` / `Buildroot` so the final artifact (`enkios.iso` or `enkios.img`) can be rebuilt deterministically.

---

## 2. Phase 1: The SUMSCII Character Encoding Standard

Before touching the Linux kernel, you must define and formalize **SUMSCII-8**, an 8-bit fixed-width character encoding that replaces ASCII.

### 2.1 Encoding Architecture (`SUMSCII-8`)
Design a 256-code-point specification (`0x00` to `0xFF`) structured as follows:
- **`0x00 – 0x1F` (Control Codes):** Retain standard POSIX/TTY control semantics (`NUL`, `LF`, `CR`, `ESC`, `BS`, `TAB`, `EOT`) to preserve hardware serial/PTY compatibility, but assign Sumerian mnemonic names in the specification.
- **`0x20 – 0x2F` (Structural Delimiters & Operators):**
  - `0x20`: Space / Clay Divider
  - `0x21 – 0x2F`: Path separator (`/`), pipe (`|`), redirect (`>`, `<`), flag prefix (`-`), wildcard (`*`), etc., mapped to distinct cuneiform punctuation/wedge glyphs.
- **`0x30 – 0x39` (Numerals):** Base-10 (or Base-60 hybrid) cuneiform numerical wedges (`0` through `9`) for system arithmetic, PIDs, and memory addresses.
- **`0x40 – 0xEF` (Core Sumerian Syllabary & Logograms):** A curated set of 176 high-frequency Sumerian CV/VC/CVC syllabograms and logograms (e.g., `𒀀` [A], `𒁀` [BA], `𒂵` [GA], `𒆠` [KI - place/directory], `𒈗` [LUGAL - root/admin], `𒁺` [DU - go/cd], `𒅆` [IGI - see/ls]).
- **`0xF0 – 0xFF` (System & Box-Drawing Glyphs):** Reserved for TUI borders, cursor blocks, and status indicators.

### 2.2 Required Deliverables for Phase 1
1. `spec/sumscii_table.json`: Complete mapping of `hex_code`, `unicode_fallback` (for host-side debugging), `sumerian_transliteration`, `glyph_name`, and `os_role`.
2. `include/sumscii.h`: C header file defining all SUMSCII character constants and classification macros.
3. `fonts/sumscii-8x16.psf`: A compiled PC Screen Font (PSF2) containing 256 custom 8x16 bitmap cuneiform glyphs rendered specifically for crisp readability on a VGA/Framebuffer Linux console.
4. `keymaps/sumscii.map`: A Linux console keymap (`loadkeys` compatible) mapping standard QWERTY physical scancodes to SUMSCII byte values.

**Acceptance Criteria:** A host-side Python verification script confirms all 256 code points are uniquely mapped, `sumscii-8x16.psf` parses cleanly with `psf2txt` / custom validator, and no Latin alphanumeric glyphs exist in the font bitmap.

---

## 3. Phase 2: Bootloader & Linux Kernel Modifications

### 3.1 Kernel Configuration & Console Subsystem
1. Fetch a Long-Term Support (LTS) Linux Kernel source tree (e.g., Linux 6.6 or 6.12 LTS).
2. Configure a minimal kernel (`defconfig` + `CONFIG_FB`, `CONFIG_FRAMEBUFFER_CONSOLE`, `CONFIG_FONT_SUPPORT`, `CONFIG_VT`).
3. **Custom Built-in Console Font:** Convert `fonts/sumscii-8x16.psf` into a kernel font C array (`lib/fonts/font_sumscii_8x16.c`) and patch `lib/fonts/Kconfig` and `lib/fonts/Makefile` so the kernel boots directly into the SUMSCII font without waiting for userspace `setfont`.
4. **Kernel Logging (`printk`) Translation Layer:** Implement a lightweight compile-time or runtime translation filter in `drivers/tty/vt/vt.c` (or a dedicated console driver) that maps internal ASCII kernel boot messages into phonetic SUMSCII syllabograms, ensuring even kernel panics and boot logs render in Cuneiform.

### 3.2 Bootloader
Configure **Limine** or **SYSLINUX/GRUB2** with a minimal configuration that loads the EnkiOS kernel and `initramfs`, displaying the boot banner exclusively using the SUMSCII bitmap font.

**Acceptance Criteria:** The kernel compiles cleanly (`bzImage`), boots in QEMU (`qemu-system-x86_64`), and outputs Cuneiform glyphs to the virtual framebuffer.

---

## 4. Phase 3: The SUMSCII C Library & Toolchain (`sumcc` & `libsumc`)

Because standard compilers (GCC/Clang) require ASCII source code, you must bridge the gap between host compilation and a native SUMSCII userspace.

### 4.1 `libsumc` (Patched `musl` libc)
Fork or patch `musl` libc to create `libsumc`:
- Rewrite `ctype` functions (`isalpha`, `isdigit`, `isspace`, `ispunct`) to evaluate against `SUMSCII-8` byte ranges.
- Update `strtol`, `atoi`, and `printf`/`snprintf` (`%d`, `%x`, `%s`) so integer-to-string formatting outputs SUMSCII cuneiform numerals (`0x30–0x39`) and hex wedges instead of ASCII digits.
- Ensure `strerror()` returns SUMSCII error descriptions.

### 4.2 `sumcc` (SUMSCII-to-C Transpiler / Wrapper)
Build a host-side compiler wrapper (`tools/sumcc`) that:
- Allows writing C programs using SUMSCII string literals and identifiers.
- Translates SUMSCII string literals into raw `\xHH` byte arrays before invoking the cross-compiler linked against `libsumc`.

**Acceptance Criteria:** A "Hello World" program compiled with `sumcc` against `libsumc` executes inside the EnkiOS initramfs and prints a valid SUMSCII byte stream with zero ASCII bytes.

---

## 5. Phase 4: Userspace, Filesystem & The Sumerian Shell (`uruk-sh`)

### 5.1 SUMSCII Filesystem Hierarchy
Replace standard FHS directory names with SUMSCII equivalents in the `initramfs` root:
- `/` -> `𒆠` (KI - Root/Earth)
- `/bin` -> `𒆠/𒂍` (E2 - House of Tools)
- `/etc` -> `𒆠/𒈨` (ME - Decrees/Config)
- `/tmp` -> `𒆠/𒅎` (IM - Clay/Temp)
- `/dev` -> `𒆠/𒀭` (DINGIR - Hardware/Devices)

### 5.2 Core Utilities (`sumutils`)
Implement a minimal, self-contained suite of POSIX-like utilities compiled with `sumcc` + `libsumc`:
- **Shell (`uruk-sh`):** Interactive command-line interpreter supporting pipes, redirection, environment variables, and job control—all parsed using SUMSCII tokens.
- **Core Commands:**
  - `igi` (`ls`): List directory contents.
  - `du` (`cd`): Change directory.
  - `sid` (`cat`): Read and output file contents.
  - `sar` (`echo` / `write`): Write SUMSCII text to stdout or files.
  - `til` (`rm`): Remove files.
  - `nam` (`ps`): List running processes with SUMSCII PIDs.
  - `hal` (`poweroff` / `reboot`): System control.

**Acceptance Criteria:** Booting into `uruk-sh` allows creating a file, writing SUMSCII text to it, listing the directory, reading the file back, and shutting down cleanly.

---

## 6. Phase 5: Automated Build & Verification Harness

Create a master `Makefile` at the repository root with the following targets:
- `make spec`: Generates SUMSCII headers, fonts, and keymaps.
- `make kernel`: Downloads, patches, and compiles the EnkiOS Linux kernel.
- `make userspace`: Builds `libsumc`, `sumcc`, `uruk-sh`, and `sumutils`.
- `make image`: Packages the kernel, `initramfs`, and bootloader into `build/enkios.iso`.
- `make test`: Launches `build/enkios.iso` in QEMU with a serial/monitor hook, runs an automated expect-style test suite sending SUMSCII scancodes, captures the framebuffer/output, and asserts **0% ASCII leakage**.

---

## 7. Master Execution Prompt (Copy-Paste to Start Agent)

Use the following prompt to initialize your Software Building Agentic Model once this document is placed in the workspace root as `enkios_agent_prompt_spec.md`:

```text
Read `enkios_agent_prompt_spec.md` in its entirety. You are now executing the EnkiOS build pipeline.

1. Begin by scaffolding the repository directory structure (`spec/`, `fonts/`, `keymaps/`, `kernel/`, `libsumc/`, `tools/`, `userspace/`, `tests/`).
2. Execute Phase 1 completely: generate `spec/sumscii_table.json`, `include/sumscii.h`, the 8x16 PSF2 bitmap font `fonts/sumscii-8x16.psf`, and the console keymap.
3. Write and run the Phase 1 verification script. Report the test results.
4. Proceed sequentially through Phases 2, 3, 4, and 5. Do not mock or stub out the kernel, libc, or shell—build functional, compilable, and bootable artifacts.
5. After Phase 5, run `make test` in QEMU and provide a final verification report including the boot log summary and confirmation of zero ASCII leakage in userspace.
```