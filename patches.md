# Concurrent DOS 3.2 changes

## XIOS cursor at cold start

The IBM PC/XT reference contains a fixed 0E0Fh color cursor. Restore
0607h for CGA. After the existing Compaq check, probe INT 10h with AH=12h,
BL=10h and BH=FFh. Accept BH=0 or 1, an active 03B4h or 03D4h CRTC at
0040:0063, and a BIOS font height of 8 through 32 at 0040:0085. Select
the bottom two scan lines on that adapter. Invalid replies leave the
legacy defaults in place.

The patch keeps the kernel size, boot layout, console records, retrace
policy and interrupt vectors unchanged. The original CRTC write routines
still own position and visibility. Enhanced monochrome setup and reset
both use the detected shape. The startup overlay is cleared before XIOS
initializes the consoles. There is no resident hook or new allocation.

PCE XT boot checks cover CGA, EGA, VGA and MDA. Controlled firmware tests
also exercise enhanced monochrome, Compaq, invalid responses and cleanup.

## XIOS console selection and WMENU

The make handler at SYSDAT:1073h recognizes Ctrl+Alt with the number
row 1-4, Tab, Esc and 0. It sends the original switch events 70h-73h
and wake event 7Dh through the same path as the keypad. The existing
consumer checks the manager state, switching restrictions and graphics.
WMENU.CMD, the console ABI and all system group sizes remain unchanged.
