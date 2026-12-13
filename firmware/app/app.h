/* app.h - the console, the shot reports and the binary dumps.
 */
#ifndef APP_H
#define APP_H

#include <stdbool.h>
#include <stdint.h>

#define FW_VERSION "0.2.5"

/* What the application needs from the platform (bsp/main.c on the board). */
void plat_write(const char *s, uint32_t n);
void plat_kick(void);                   /* refresh the watchdog */
uint32_t plat_vref_mv(void);            /* measure VREF+; only while no shot runs */
const char *plat_clock_name(void);
bool plat_clock_ready(void);            /* false while a clock failure waits to be handled */
const char *plat_silicon(void);         /* the STM32's silicon revision (which errata apply) */
const char *plat_watchdog_mode(void);   /* whether a debugger halt freezes the watchdog */
int plat_emu(const char *mode);         /* bench XFER emulator: "off" or a mode; -1 if unknown */
const char *plat_pin_map(void);         /* this build's control pins: "straight" or "rev_E_swap" */
const char *plat_seating(void);         /* the PB7/PC7 check: straight, rev_E_mirror, unsure */
bool plat_pins_ok(void);                /* the pin map matches the seating (or the emulator is on) */

void app_init(uint32_t vref_mv, const char *reset_cause);
void app_char(int c);                   /* one received console character */
void app_poll(void);                    /* main loop: results, reports, runs */
void app_abort(void);                   /* stop the shot and any run (the abort command) */
void app_button(bool pressed, uint32_t now); /* B1's level, every main-loop pass, with hw_now():
                                           idle, a press starts one shot; busy, it aborts */
bool app_shot_running(void);

#endif
