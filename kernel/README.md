# IBM PC/XT 3.2 kernel reconstruction

The only external build tools are make, Python 3 and ASM86. The immutable
129,792-byte input in `base/ccpm.sys` has SHA-256
`d044ec28ac1cd5ee9b481c3feb00a39f8a1d9b61f70122f0e32afeb0fe2414ae`.

## Layout

File offsets are hexadecimal, end exclusive. The last split is a convenient
boundary after the XIOS boot tables. The rest is retained as a single opaque
slice. The generated `components/manifest.json` records sizes and hashes.

| Slice | Start | End |
|---|---:|---:|
| CMD header | 00000 | 00080 |
| Code group | 00080 | 08AE0 |
| SYSDAT prefix | 08AE0 | 096E0 |
| XIOS and boot tables | 096E0 | 0FB20 |
| Remaining data, residents and padding | 0FB20 | 1FB00 |

## Cold start

Assembly offsets are relative to the data group at file offset 08AE0h.
The entry at 0C00h jumps to 666Eh. The call at 667Eh invokes the Compaq
probe at 687Ah, immediately followed by console initialization at 68A9h.
CS and DS address the same writable segment at this point.

`xiosorg.a86` reconstructs the relevant original instructions and data.
`xioscur.a86` supplies only these ranges.

| SYSDAT offset | Role |
|---|---|
| 39FB-39FC | Default color cursor word |
| 3F80-3FD9 | 90-byte cold-start routine in the uninitialized row list |
| 687A-6881 | Eight-byte call and cleanup, replacing the ROM address setup |

The console row list starts at 3F7Fh. The routine at 3600h builds it
using the per-console list pointers. The overlay executes once before
the first list is built. It replays the displaced eight bytes and calls
the original comparison at 6882h. It returns with ES:DI pointing to the
overlay, AX zero, CX 64 and DF clear. The hook outside the buffer clears
all 128 borrowed bytes and restores ES before returning.

Color select and reset copy 39FBh to the console record at BX+2Ch.
Monochrome uses immediate operands at 32CEh and 27E2h. Only an enhanced
monochrome response updates those two words in RAM before use. The original
cursor display, hide and position functions require no changes.

`build.py` rejects a different input hash, changed slices, invalid H86
records, mismatched original instructions or edits outside the
permitted regions for each patch. `tests/cursor.asm` is a disposable DOS test harness.
The production kernel uses ASM86 exclusively.

## Keyboard event path

`xioskeys.a86` replaces the four-byte Scroll Lock test at 1073h with a
jump and a NOP. The 65-byte handler occupies 0CC0h through 0D00h, between
the service routine ending at 0CB4h and the SETUP label at 0D70h. The
builder checks the zero-filled reserve and marker separately from the
temporary cursor overlay. The handler remains resident in the same XIOS
allocation. It uses no extra stack.

The IRQ filters releases and modifiers before this point. In 3.2 the
Ctrl and Alt bits at 1376h are 04h and 08h. The foreground console at
3A04h is zero-based. The branch at 109Eh tags the key as special, then
121Ah clears bit 7 and stores the code. The native handlers at 18B7h
and 18C5h retain WMENU and console ownership checks. Other keys replay
the Scroll Lock comparison and continue at 1077h or 1080h.

The NASM test harness redirects only the two fallback continuations and
the exit after the native event store in a disposable copy. It exercises
84 scans, all 256 modifier bytes and four foreground consoles. The PCE
test checks both visible text and the foreground console and manager state.
