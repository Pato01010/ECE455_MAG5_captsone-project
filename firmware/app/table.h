/* table.h - the readable console output: plain-English tables for a person at a terminal.
 *
 * "output table" (the default after every reset) prints these; "output data" prints the key=value lines
 * instead (SHOT, CHECK, TIME, FIT, PATHA, STATUS ...), which tools/mag.py reads and the survey CSV is made
 * from. mag.py switches to data for each command and back to table at the end. The numbers are the same
 * in both; only the layout and the names differ.
 */
#ifndef TABLE_H
#define TABLE_H

#include <stdbool.h>
#include <stdint.h>

#include "fit.h"
#include "gps.h"
#include "patha.h"
#include "shot.h"

void table_line(const char *s);             /* one line as it is */
void table_rule(void);                      /* a line of '=' */
/* A section heading, with the column names (NULL for none). */
void table_head(const char *title, const char *value, const char *needed, const char *pass);
/* One row: the label, then the value, what is needed and whether it passed (NULL = empty). */
void table_row(const char *label, const char *value, const char *needed, const char *pass);

/* The GPS rows of a shot or of the gps command. */
void table_gps_rows(const gps_fields_t *g);

/* Everything one shot's report needs. */
typedef struct {
    uint32_t id;
    const shot_result_t *r;
    const char *result;         /* "ok", "invalid", "aborted" or "no_fid" */
    bool have_fit;              /* the record was complete and fitted */
    const fit_result_t *fit;
    double density;             /* noise_density_ratio(); <= 0 if not measured */
    uint32_t fit_ms;
    const patha_result_t *pa;
    const char *pa_skipped;     /* why Path A did not run ("no_fit", "untuned", "snr_below_15"); NULL if it ran */
    bool clk_on;                /* the GPS measured the clock */
    double clk_k;               /* ticks_per_s / TICK_HZ */
    uint32_t clk_s;
    float mv_per_code;
    uint32_t t_stamp;           /* the TIM2 time the GPS fields are for */
    const char *stamp_at;       /* "rec0", "gate_off" or "arm" */
} table_shot_t;

void table_shot(const table_shot_t *s);

/* The reason a shot stopped or is unusable, as a sentence; "" for R_NONE. */
const char *table_reason(shot_reason_t r);

/* The clock and watchdog names of plat_clock_name() / plat_watchdog_mode(), in words. */
const char *table_clock_words(const char *name);
const char *table_watchdog_words(const char *mode);

#endif
