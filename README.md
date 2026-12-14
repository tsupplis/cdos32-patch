# Selective patching of Concurrent DOS 3.2

This project rebuilds the IBM PC/XT kernel dated 19 October 1984 with an
adapter-aware text cursor and compact-keyboard shortcuts. It follows the selective reconstruction approach
used for Concurrent DOS XM 6.21. All build inputs are local.

## Console switching and WMENU

| Keys | Action |
|---|---|
| Ctrl+Alt+1 through Ctrl+Alt+4 | Select the first through fourth virtual consoles |
| Ctrl+Alt+Tab | Cycle to the next console, wrapping after the fourth |
| Ctrl+Alt+0 or Ctrl+Alt+Esc | Wake the installed window manager |
| Esc in WMENU | Hide the menu |

Use the number row for the new shortcuts. Original Ctrl+keypad 1-4 and
Ctrl+keypad-Plus still work. Console switching works independently of WMENU.
Run the original WMENU.CMD once to enable the menu. The 320K reference
floppy does not include that command. XIOS handles the bindings and WMENU
requires no modification.

## Text cursor

The reference uses scan lines 14-15 on every color display. On a 14-line
EGA or 8-line CGA cell both lines fall outside the character. The patched
XIOS selects the shape once at cold start, before initializing the four
virtual consoles. Scan line numbers start at zero.

| Display | Cell height | Cursor start-end |
|---|---:|---:|
| CGA | 8 | 6-7 |
| EGA/VGA, color or monochrome | 8 | 6-7 |
| EGA/VGA, color or monochrome | 14 | 12-13 |
| EGA/VGA, color or monochrome | 16 | 14-15 |
| Original MDA | 14 | 11-12 (legacy default) |
| Legacy Compaq color | 13 | 11-12 (legacy default) |

The patch leaves the original VGA shape unchanged for a 16-line font.
Applications that replace the font or program the cursor after boot retain
control. See [patches.md](patches.md) for scope and [kernel notes](kernel/README.md)
for the disassembly and overlay lifetime.

## Build and verification

Run from the project root with make, Python 3 and cpm86_asm86 installed.

```sh
make
make check
make check-unit
```

Run `make dist` to build and verify the patched kernel, then package it
as `ccpm.zip` in the project root. The archive contains only `ccpm.sys`.
`make clean` also removes the archive.

- `kernel/ccpm.sys` is the patched 129,792-byte kernel.
- `kernel/ccpmorg.sys` reconstructs `base/ccpm.sys` byte for byte.
- `make check` verifies the original fragments, component boundaries,
  permitted changes and both complete outputs.
- `make check-unit` runs 16 firmware and cleanup cases plus 86,016 keyboard
  cases using NASM and emu2.
- `make clean` removes generated binaries, listings and component files.

For optional native tests, supply a PCE XT configuration with CGA, MDA,
EGA and VGA definitions, its ROMs and the matching 320K floppy. The test
accepts the reference floppy or the same floppy containing the current build.

```sh
make check-pce CONFIG=/path/to/ibmxt.cfg DISK=/path/to/cdos-3.2.img
```

The test boots disposable images under pce-ibmpc, checks the prompt and
keyboard echo, reads the actual CRTC settings twice and checks the four
console records in RAM. A separate VGA session exercises the original
keypad shortcuts, direct selection, Tab wraparound and typed text on each
console. Add `WMENU=/path/to/wmenu.cmd` to test the original 3.2 manager
on a temporary B drive, including all three wake keys and Esc to hide it.
It leaves the supplied configuration and disk alone.

## Installation

Keep the original disk available. Replace only the matching CCPM.SYS while
preserving its boot position, attributes and allocation. Reboot to activate
the change. Restore the original kernel for rollback. The build rejects
other variants, including kernels with different setup data.
