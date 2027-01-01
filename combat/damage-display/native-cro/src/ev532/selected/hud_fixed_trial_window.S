.syntax unified
.arm
.text
.global hud_trial_window_begin
.global hud_trial_window_tick
.global hud_trial_window_close
/* Isolated ordinary-ABI policy helper, NOT linked/installed.
 * Caller owns and serializes a fresh 16-byte control for the cold session.
 * words: state(0=fresh,1=active,2=closed), start, duration, last_tick.
 * r0=control. begin: r1=now, r2=duration in caller's monotonic clock units.
 * Duration must be 1..0x7fffffff. No clock source is selected here.
 * begin returns 1 once. tick(r1=now) returns 1 at most once per distinct
 * tick while elapsed < duration; first tick at start is intentionally skipped.
 * Clock must advance <2^31 units between calls; wrapping is supported.
 * close is terminal even before begin. No reset, allocation or release.
 * A 1 return is permission only, NOT proof of submitted/presented pixels.
 */
hud_trial_window_begin:
    ldr r3,[r0]
    cmp r3,#0
    bne denied
    cmp r2,#0
    ble denied
    str r1,[r0,#4]
    str r2,[r0,#8]
    str r1,[r0,#12]
    mov r3,#1
    str r3,[r0]
    mov r0,#1
    bx lr
hud_trial_window_tick:
    ldr r3,[r0]
    cmp r3,#1
    bne denied
    ldr r3,[r0,#4]
    sub r3,r1,r3
    ldr r2,[r0,#8]
    cmp r3,r2
    bhs hud_trial_window_close
    ldr r3,[r0,#12]
    cmp r1,r3
    beq denied
    str r1,[r0,#12]
    mov r0,#1
    bx lr
hud_trial_window_close:
    mov r3,#2
    str r3,[r0]
denied:
    mov r0,#0
    bx lr
