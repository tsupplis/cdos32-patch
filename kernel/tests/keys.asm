; Exercise the make hook directly, including inputs filtered earlier by
; the IRQ. The IRQ itself still owns releases, modifiers and Ctrl-Alt-Del.
bits 16
cpu 8086
org 100h
        jmp     start
align 16, db 0
xios:   incbin  "xios.bin"
; Code addresses are relative to the embedded data group. Near CALL uses
; the same relative displacement, while DS points at the embedded group.
start:
        mov     ax,cs
        add     ax,(xios-$$+100h)/16
        mov     ds,ax
        mov     byte [3a04h],0
console:
        mov     byte [1376h],0
modifier:
        xor     si,si
scan:
        mov     word [136ch],5555h
        mov     ax,si
        mov     ah,40h
        mov     [1374h],al
        call    xios+1073h
        pushf
        pop     dx
        and     dx,1
        mov     bl,[1376h]
        and     bl,0ch
        cmp     bl,0ch
        jne     ordinary
        cmp     si,15
        je      next
        cmp     si,11
        je      wake
        cmp     si,1
        je      wake
        cmp     si,2
        jb      ordinary
        cmp     si,5
        ja      ordinary
        mov     bx,si
        add     bx,0ff6eh
        jmp     event
next:
        mov     bl,[3a04h]
        xor     bh,bh
        mov     bl,[cs:cycle+bx]
        mov     bh,0ffh
        jmp     event
wake:
        mov     bx,0ff7dh
event:
        cmp     [136ch],bx
        jne     fail
        jmp     advance
ordinary:
        cmp     word [136ch],5555h
        jne     fail
        mov     bx,si
        mov     bh,40h
        cmp     ax,bx
        jne     fail
        cmp     si,46h
        jne     normal
        xor     dx,1
normal:
        or      dx,dx
        jnz     fail
advance:
        inc     si
        cmp     si,54h
        jb      scan
        inc     byte [1376h]
        jz      doneflags
        jmp     modifier
doneflags:
        inc     byte [3a04h]
        cmp     byte [3a04h],4
        je      done
        jmp     console
fail:
        mov     ax,4c01h
        int     21h
done:
        mov     ax,4c00h
        int     21h
cycle:  db 71h,72h,73h,70h
