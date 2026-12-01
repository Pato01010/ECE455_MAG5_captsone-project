/* table.c - the readable console output (table.h).
 *
 * Every row is "  label", then the value at COL_VALUE, what it needs at COL_NEEDED and whether it passed at
 * COL_PASS, so a shot's checks line up as a table in any terminal. Lines stay under 100 characters.
 * The limits printed come from config.h, so a changed threshold shows here as well.
 */
#include "table.h"

#include <math.h>
#include <string.h>

#include "app.h"
#include "config.h"
#include "fmt.h"

#define COL_VALUE   46u
#define COL_NEEDED  68u
#define COL_PASS    86u
#define RULE_LEN    96u

/* A small text buffer for one table cell. */
typedef struct {
    char b[96];
    fmt_t f;
} cell_t;

static fmt_t *cell(cell_t *c)
{
    fmt_init(&c->f, c->b, sizeof c->b);
    return &c->f;
}

static const char *num(cell_t *c, double v, int decimals, const char *unit)
{
    fmt_t *f = cell(c);
    fmt_fix(f, v, decimals);
    if (unit) { fmt_str(f, " "); fmt_str(f, unit); }
    return c->b;
}

static void fix_signed(fmt_t *f, double v, int decimals)
{
    if (v >= 0.0) fmt_str(f, "+");
    fmt_fix(f, v, decimals);
}

static void emit(fmt_t *f)
{
    fmt_str(f, "\r\n");
    plat_write(f->buf, f->len);
}

void table_line(const char *s)
{
    plat_write(s, (uint32_t)strlen(s));
    plat_write("\r\n", 2u);
}

void table_rule(void)
{
    char b[RULE_LEN + 1u];
    memset(b, '=', RULE_LEN);
    b[RULE_LEN] = '\0';
    table_line(b);
}

/* Columns up to the last one with text: an empty cell at the end leaves no trailing spaces. */
static void columns(fmt_t *f, const char *value, const char *needed, const char *pass)
{
    const bool has_pass = pass && *pass;
    const bool has_needed = has_pass || (needed && *needed);
    const bool has_value = has_needed || (value && *value);
    if (has_value) { fmt_pad_to(f, COL_VALUE); if (value) fmt_str(f, value); }
    if (has_needed) { fmt_pad_to(f, COL_NEEDED); if (needed) fmt_str(f, needed); }
    if (has_pass) { fmt_pad_to(f, COL_PASS); fmt_str(f, pass); }
}

void table_head(const char *title, const char *value, const char *needed, const char *pass)
{
    char b[200];
    fmt_t f;
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, title);
    columns(&f, value, needed, pass);
    emit(&f);
}

void table_row(const char *label, const char *value, const char *needed, const char *pass)
{
    char b[200];
    fmt_t f;
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "  ");
    fmt_str(&f, label);
    columns(&f, value, needed, pass);
    emit(&f);
}

/* A check that may not have run: its value, or "not run" and no verdict. */
static void check_row(const char *label, bool ran, const char *value, const char *needed, bool ok)
{
    table_row(label, ran ? value : "not run", needed, ran ? (ok ? "yes" : "NO") : "");
}

const char *table_reason(shot_reason_t r)
{
    switch (r) {
    case R_NONE: return "";
    case R_USER_ABORT: return "stopped by the abort command or the B1 button";
    case R_XFER_DEAD: return "no relay feedback before the shot: no 12 V on the bus, or K1's rest contact or F2 open";
    case R_NO_RELEASE_STEP: return "the receive relay did not let go when the relay command rose (no relay board?)";
    case R_K1_NOT_OPERATED: return "K1 did not switch on: the feedback was still high 25 ms after the relay command";
    case R_OVERCURRENT: return "coil current above the 1.6 A limit: the gate was switched off at once";
    case R_GATE_GUARD: return "the hardware time limit switched the gate off (the firmware was late)";
    case R_CLOCK: return "the crystal clock stopped during the shot";
    case R_MISSED_TRANSFER: return "K1 did not return to rest after the shot (feedback low 38-40 ms after gate off)";
    case R_NO_PICKUP: return "the receive relay did not switch the coil to the amplifier after the shot";
    case R_XFER_DROPPED: return "the relay feedback dropped during the recording";
    case R_RECORD_SHORT: return "the recording ended early (shorter than 0.94 s)";
    default: return "unknown";
    }
}

const char *table_clock_words(const char *name)
{
    if (strcmp(name, "HSE_crystal") == 0) return "crystal (HSE)";
    if (strcmp(name, "HSE_TCXO") == 0) return "TCXO (HSE bypass)";
    if (strcmp(name, "HSI_1pct") == 0) return "internal RC, 1 % (the crystal did not start)";
    return name;
}

const char *table_watchdog_words(const char *mode)
{
    if (strcmp(mode, "runs_when_halted") == 0) return "keeps running when a debugger halts the chip";
    if (strcmp(mode, "frozen_when_halted") == 0) return "frozen when a debugger halts the chip (debug build)";
    return mode;
}

/* ---- GPS ---------------------------------------------------------------------------------------- */
static void degrees(fmt_t *f, double v, const char *pos, const char *neg)
{
    fmt_fix(f, fabs(v), 7);
    fmt_str(f, v < 0.0 ? neg : pos);
}

void table_gps_rows(const gps_fields_t *g)
{
    cell_t c;
    fmt_t *f;
    if (!g->have_utc && g->fix == 0u && !g->have_sats) {
        table_row("GPS", "no data: not connected, or no fix yet", NULL, NULL);
        return;
    }
    f = cell(&c);
    if (g->have_utc) gps_format_utc(f, g->utc_whole, g->utc_frac);
    else fmt_str(f, "unknown (no pulse with a time yet)");
    table_row("Time (UTC)", c.b, NULL, NULL);

    f = cell(&c);
    if (g->fix == 0u) fmt_str(f, "no fix");
    else if (g->fix == 1u) fmt_str(f, "GPS fix");
    else if (g->fix == 2u) fmt_str(f, "differential GPS fix");
    else { fmt_str(f, "fix quality "); fmt_u32(f, g->fix); }
    if (g->have_sats) { fmt_str(f, ", "); fmt_u32(f, g->sats); fmt_str(f, " satellites"); }
    if (g->have_hdop) { fmt_str(f, ", HDOP "); fmt_fix(f, g->hdop, 2); }
    table_row("Fix", c.b, NULL, NULL);

    if (g->have_pos) {
        f = cell(&c);
        degrees(f, g->lat, " N", " S");
        fmt_str(f, ", ");
        degrees(f, g->lon, " E", " W");
        if (g->have_alt) { fmt_str(f, ", "); fmt_fix(f, g->alt_m, 1); fmt_str(f, " m"); }
        table_row("Position", c.b, NULL, NULL);
        if (g->have_pos_age) table_row("Position age", num(&c, g->pos_age_s, 2, "s older than the time"), NULL, NULL);
    }
    if (g->have_speed || g->have_course) {
        f = cell(&c);
        if (g->have_speed) { fmt_fix(f, g->speed_mps, 2); fmt_str(f, " m/s"); }
        if (g->have_speed && g->have_course) fmt_str(f, ", ");
        if (g->have_course) { fmt_fix(f, g->course_deg, 1); fmt_str(f, " degrees"); }
        table_row("Speed and heading", c.b, NULL, NULL);
    }
}

/* ---- One shot ----------------------------------------------------------------------------------- */
static void shot_checks(const shot_result_t *r)
{
    cell_t v, n;
    fmt_t *f;

    table_head("Relay feedback (XFER) checks", "Measured", "Needed", "Pass");
    check_row("Feedback present before the shot", r->a_ran, num(&v, (double)r->a_mv / 1000.0, 3, "V"),
              num(&n, XFER_HIGH_MV / 1000.0, 2, "V or more"), r->a_ok);
    f = cell(&v);
    fix_signed(f, (double)r->a2_step_mv, 1);
    fmt_str(f, " mV");
    check_row("Receive relay let go (1 ms after relay on)", r->a2_ran, v.b, num(&n, A2_MIN_STEP_MV, 0, "mV or more"),
              r->a2_ok);
    check_row("K1 switched on (25 ms after relay on)", r->b_ran, num(&v, (double)r->b_mv / 1000.0, 3, "V"),
              num(&n, XFER_LOW_MV / 1000.0, 2, "V or less"), r->b_ok);
    f = cell(&v);
    for (int i = 0; i < 3; i++) {
        if (i) fmt_str(f, ", ");
        fmt_fix(f, (double)r->c_mv[i] / 1000.0, 2);
    }
    fmt_str(f, " V");
    check_row("K1 back at rest (38, 39, 40 ms after off)", r->cd_ran, v.b, num(&n, XFER_HIGH_MV / 1000.0, 2, "V or more"),
              r->c_ok);
    if (r->cd_ran && r->d.rose)
        table_row("K1 rest contact closed (after gate off)", num(&v, r->d.t_rise_us / 1000.0, 2, "ms"), NULL, NULL);
    else
        table_row("K1 rest contact closed (after gate off)", r->cd_ran ? "never" : "not run", NULL, NULL);
    check_row("Receive relay picked up (step)", r->cd_ran && r->d.rose, num(&v, (double)r->d.step_mv, 1, "mV"),
              num(&n, D_MIN_STEP_MV, 0, "mV or more"), r->d.ok);
    f = cell(&n);
    fmt_fix(f, D_PICKUP_MIN_US / 1000.0, 1);
    fmt_str(f, " to ");
    fmt_fix(f, D_PICKUP_MAX_US / 1000.0, 1);
    fmt_str(f, " ms");
    {
        const bool ran = r->cd_ran && r->d.pickup_us >= 0;
        table_row("Receive relay pickup time (after K1)", ran ? num(&v, r->d.pickup_us / 1000.0, 2, "ms") : "not run",
                  n.b, ran ? (r->d.pickup_flag ? "outside (logged only)" : "yes") : "");
    }
    {
        const bool ran = r->ev_done[EV_REC_START];
        table_row("Feedback held during the recording", ran ? (r->watch_tripped ? "dropped" : "held") : "not run",
                  "held", ran ? (r->watch_tripped ? "NO" : "yes") : "");
    }
}

static void current_row(const char *label, bool done, double mv, bool dry)
{
    cell_t v, n;
    const char *pass = "";
    if (done && !dry) pass = mv > ISENSE_ABORT_MV ? "HIGH" : (mv < ISENSE_LOW_MV ? "low (logged only)" : "yes");
    if (dry) {
        table_row(label, done ? num(&v, mv / 1000.0, 3, "A") : "not run", "about 0 A (dry run)", pass);
        return;
    }
    fmt_t *f = cell(&n);
    fmt_fix(f, ISENSE_LOW_MV / 1000.0, 2);
    fmt_str(f, " to ");
    fmt_fix(f, ISENSE_ABORT_MV / 1000.0, 2);
    fmt_str(f, " A");
    table_row(label, done ? num(&v, mv / 1000.0, 3, "A") : "not run", n.b, pass);
}

static void shot_timing(const shot_result_t *r)
{
    static const char *const ev_label[EV_COUNT] = {
        "Feedback capture started", "Relay command on (RLY_CMD)", "Gate on (GATE_CMD)", "Gate off",
        "Relay command off", "Tuning on (TUNE)", "Amplifier unblanked (BLANK2 off)", "Recording started",
        "Recording ended",
    };
    cell_t v;
    fmt_t *f;
    uint32_t anchor;
    if (r->ev_done[EV_GATE_OFF]) {
        anchor = r->t_gate_off;
        table_head("Timing, ms after the gate turned off", NULL, NULL, NULL);
    } else if (r->ev_done[EV_RLY_ON]) {
        anchor = r->t_rly;
        table_head("Timing, ms after the relay command rose (the gate never came on)", NULL, NULL, NULL);
    } else {
        anchor = r->ev_t[EV_ARM] + (uint32_t)ARM_TO_RLY_US * TICKS_PER_US;
        table_head("Timing, ms after the planned relay command (it never rose)", NULL, NULL, NULL);
    }
    for (int e = 0; e < EV_COUNT; e++)
        if (r->ev_done[e]) table_row(ev_label[e], num(&v, shot_us(r->ev_t[e], anchor) / 1000.0, 3, NULL), NULL, NULL);
    if (r->ev_done[EV_GATE_ON] && r->ev_done[EV_GATE_OFF])
        table_row("Polarized for", num(&v, shot_us(r->t_gate_off, r->t_gate_on) / 1000.0, 3, "ms"), NULL, NULL);
    f = cell(&v);
    fmt_u32(f, r->n_rec);
    fmt_str(f, " samples, ");
    fmt_u32(f, r->n_edges);
    fmt_str(f, " comparator edges");
    if (r->edges_overflow) fmt_str(f, " (edge buffer full)");
    table_row("Recorded", v.b, NULL, NULL);
}

static void shot_measurement(const table_shot_t *s)
{
    const fit_result_t *fit = s->fit;
    cell_t v;
    fmt_t *f;

    table_head("Measurement", NULL, NULL, NULL);
    if (!s->have_fit) {
        table_row("Magnetic field", "none: no complete recording", NULL, NULL);
        return;
    }
    const double mv = (double)s->mv_per_code;
    const double snr = fit->resid_rms > 0.0 ? fit->amp / fit->resid_rms : 0.0;
    const double fsig = (s->density > 0.0 ? fit->f_sigma_hz * sqrt(s->density) : fit->f_sigma_hz) * s->clk_k;
    const double f_hz = fit->f_hz * s->clk_k;
    if (fit->status == FIT_OK || fit->status == FIT_E_DECAY) {
        f = cell(&v);
        fmt_fix(f, f_hz / GAMMA_HZ_PER_UT * 1000.0, 3);
        fmt_str(f, " nT, uncertainty ");
        fmt_fix(f, fsig / GAMMA_HZ_PER_UT * 1000.0, 3);
        fmt_str(f, " nT");
        table_row("Magnetic field", v.b, NULL, NULL);
        f = cell(&v);
        fmt_fix(f, f_hz, 6);
        fmt_str(f, " Hz, uncertainty ");
        fmt_fix(f, fsig, 6);
        fmt_str(f, " Hz");
        table_row("Precession frequency", v.b, NULL, NULL);
    } else {
        table_row("Magnetic field", "none: the fit failed", NULL, NULL);
    }
    f = cell(&v);
    if (s->clk_on) {
        fmt_str(f, "from the GPS, ");
        fix_signed(f, (s->clk_k - 1.0) * 1e6, 3);
        fmt_str(f, " ppm over ");
        fmt_u32(f, s->clk_s);
        fmt_str(f, " s of pulses");
    } else {
        fmt_str(f, "none: no GPS clock, the crystal is taken as exact");
    }
    table_row("Clock correction", v.b, NULL, NULL);
    table_row("Signal at the recording start", num(&v, fit->amp * mv, 2, "mV"), NULL, NULL);
    table_row("Noise", num(&v, fit->resid_rms * mv, 2, "mV rms"), NULL, NULL);
    table_row("Signal to noise", num(&v, snr, 2, NULL), NULL, NULL);
    table_row("Decay time (T2)", num(&v, fit->decay_per_s > 0.0 ? 1.0 / fit->decay_per_s : 0.0, 3, "s"), NULL, NULL);
    f = cell(&v);
    switch (fit->status) {
    case FIT_OK:
        fmt_str(f, "converged in ");
        fmt_u32(f, (uint32_t)fit->iterations);
        fmt_str(f, " steps, ");
        fmt_u32(f, s->fit_ms);
        fmt_str(f, " ms");
        break;
    case FIT_E_DECAY: fmt_str(f, "no decay: a steady signal (a generator), or none"); break;
    case FIT_E_NOPEAK: fmt_str(f, "no signal peak between 900 and 3000 Hz"); break;
    case FIT_E_DIVERGED: fmt_str(f, "did not converge"); break;
    default: fmt_str(f, "could not run"); break;
    }
    table_row("Fit", v.b, NULL, NULL);

    f = cell(&v);
    if (s->pa_skipped) {
        fmt_str(f, "skipped: ");
        if (strcmp(s->pa_skipped, "untuned") == 0) fmt_str(f, "untuned shot (it needs tuned)");
        else if (strcmp(s->pa_skipped, "snr_below_15") == 0) fmt_str(f, "signal to noise below 15");
        else fmt_str(f, "no usable fit");
    } else if (s->pa->status != PATHA_OK) {
        fmt_str(f, s->pa->status == PATHA_E_FEW ? "failed: too few comparator edges" : "failed: the fit was unusable");
    } else {
        fmt_fix(f, s->pa->f_hz * s->clk_k, 6);
        fmt_str(f, " Hz, ");
        fix_signed(f, (s->pa->f_hz - fit->f_hz) * s->clk_k / GAMMA_HZ_PER_UT * 1000.0, 3);
        fmt_str(f, " nT from the fit");
    }
    table_row("Comparator estimate (Path A)", v.b, NULL, NULL);
}

void table_shot(const table_shot_t *s)
{
    const shot_result_t *r = s->r;
    const bool dry = r->p.dry;
    const bool aborted = strcmp(s->result, "aborted") == 0;
    char b[200];
    fmt_t f;

    table_rule();
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "Shot ");
    fmt_u32(&f, s->id);
    fmt_str(&f, dry ? ": dry run, " : ": real shot, ");
    fmt_fix(&f, (double)r->p.t_pol_us / 1e6, 3);
    fmt_str(&f, " s polarization, ");
    fmt_str(&f, r->p.tuned ? "tuned" : "untuned");
    emit(&f);
    if (dry) table_line("Dry run: no control line moved. The checks are measured but do not stop it.");
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "Result: ");
    if (aborted) fmt_str(&f, "STOPPED");
    else if (dry) fmt_str(&f, "dry run finished");
    else if (strcmp(s->result, "ok") == 0) fmt_str(&f, "OK, a usable recording");
    else if (strcmp(s->result, "no_fid") == 0) fmt_str(&f, "NO SIGNAL. Every check passed, but no decay stood above the noise");
    else fmt_str(&f, "NOT USABLE. The recording was made, but a check failed");
    emit(&f);
    if (r->reason != R_NONE && (aborted || !dry)) {
        fmt_init(&f, b, sizeof b);
        fmt_str(&f, "Reason: ");
        fmt_str(&f, table_reason(r->reason));
        emit(&f);
    }

    table_line("");
    shot_checks(r);
    table_line("");
    table_head("Coil current (I_SENSE, 1 V = 1 A)", "Measured", dry ? "Expected" : "Normal", dry ? NULL : "Pass");
    current_row("Halfway through polarizing", r->i_mid_done, r->i_mid_code * (double)s->mv_per_code, dry);
    {
        char label[48];
        fmt_t l;
        fmt_init(&l, label, sizeof label);
        fmt_u32(&l, ISENSE_LOG_END_US / 1000u);
        fmt_str(&l, " ms before the gate turned off");
        current_row(label, r->i_end_done, r->i_end_code * (double)s->mv_per_code, dry);
    }
    table_line("");
    shot_timing(r);
    table_line("");
    shot_measurement(s);
    table_line("");
    {
        gps_fields_t g;
        const char *at = strcmp(s->stamp_at, "rec0") == 0 ? "GPS, at the recording start"
                         : (strcmp(s->stamp_at, "gate_off") == 0 ? "GPS, when the gate turned off"
                                                                 : "GPS, when the shot started");
        table_head(at, NULL, NULL, NULL);
        gps_fields(s->t_stamp, &g);
        table_gps_rows(&g);
    }
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "End of shot ");
    fmt_u32(&f, s->id);
    fmt_str(&f, ".\r\n");
    emit(&f);
}
