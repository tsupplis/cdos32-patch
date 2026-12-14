; DOS-only test harness. The real XIOS code runs with CS = DS.
bits 16
cpu 8086
org 100h
%include "case.inc"

        cld
        mov     dx,video
        mov     ax,2510h
        int     21h
        mov     ax,40h
        mov     es,ax
        mov     word [es:63h],PORT
        mov     word [es:85h],HEIGHT
%if COMPAQ
        mov     ax,0f000h
        mov     es,ax
        mov     di,0ffeah
        mov     si,signature
        mov     cx,6
        rep     movsb
%endif
        mov     ax,cs
        add     ax,(payload-$$+100h)/16
        mov     [target+2],ax
        mov     ds,ax
        mov     es,ax
        call    far [cs:target]
        cmp     byte [cs:probed],1
        jne     failed
        mov     ax,ds
        cmp     ax,[cs:target+2]
        jne     failed
        mov     ax,es
        cmp     ax,[cs:target+2]
        jne     failed
        cmp     word [39fbh],COLOR
        jne     failed
        cmp     word [27e2h],MONO
        jne     failed
        cmp     word [32ceh],MONO
        jne     failed
%if COMPAQ
        cmp     byte [39fdh],0
        jne     failed
        cmp     byte [22b8h],0fh
        jne     failed
        cmp     word [3b5dh],3b6fh
        jne     failed
%else
        cmp     byte [39fdh],8
        jne     failed
        cmp     word [3b5dh],3b5fh
        jne     failed
%endif
        xor     ax,ax
        mov     di,3f80h
        mov     cx,64
        repe    scasw
        jne     failed
        mov     ax,4c00h
        int     21h

video:
        cmp     ah,12h
        jne     failed
        cmp     bx,0ff10h
        jne     failed
        inc     byte [cs:probed]
        mov     bh,ADAPTER
        iret
failed:
        mov     ax,4c01h
        int     21h

signature db 'COMPAQ'
probed  db 0
target  dw 0,0
align 16, db 0
payload: incbin "xios.bin"
