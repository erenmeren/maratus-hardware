/* A* on a two-layer grid for lmaze.py (ctypes). State = (layer, dir, j, i); dir 0..7 = last step, 8 = start,
   9 = just after a via. Same cost model as lmaze.astar: step cost * cell cost, turn penalty, via cost per cell. */
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

static const int DJ[8] = {0, 1, 1, 1, 0, -1, -1, -1};
static const int DI[8] = {1, 1, 0, -1, -1, -1, 0, 1};

typedef struct { float f; int64_t s; } item;
static item *heap; static int64_t hn, hcap;
static void push(float f, int64_t s) {
    if (hn == hcap) { hcap = hcap ? hcap * 2 : 1 << 20; heap = realloc(heap, hcap * sizeof(item)); }
    int64_t k = hn++;
    while (k > 0) { int64_t p = (k - 1) / 2; if (heap[p].f <= f) break; heap[k] = heap[p]; k = p; }
    heap[k].f = f; heap[k].s = s;
}
static item pop(void) {
    item top = heap[0], last = heap[--hn];
    int64_t k = 0;
    for (;;) {
        int64_t c = 2 * k + 1;
        if (c >= hn) break;
        if (c + 1 < hn && heap[c + 1].f < heap[c].f) c++;
        if (heap[c].f >= last.f) break;
        heap[k] = heap[c]; k = c;
    }
    if (hn > 0) heap[k] = last;
    return top;
}

/* tr[L], mk[L]: ny*nx; cost[L] float; vc float; ta, tb: per cell bit 1 = F terminal, 2 = B terminal.
   Returns path length written to out (state indices, goal first), 0 if none, -1 if out too small. */
int64_t astar(int ny, int nx, const uint8_t *trF, const uint8_t *trB, const uint8_t *mF, const uint8_t *mB, const uint8_t *m2F, const uint8_t *m2B,
              const uint8_t *vb, const float *cF, const float *cB, const float *vc, const uint8_t *ta, const uint8_t *tb,
              int layers, float turn, float hw, int64_t limit, int64_t *out, int64_t omax, int64_t *nstates) {
    int64_t N = (int64_t)ny * nx, S = 20 * N;
    float *g = malloc(S * sizeof(float));
    int64_t *prev = malloc(S * sizeof(int64_t));
    uint8_t *closed = calloc(S, 1);
    const uint8_t *tr[2] = {trF, trB}, *mk[2] = {mF, mB}, *m2[2] = {m2F, m2B};
    const float *cost[2] = {cF, cB};
    for (int64_t k = 0; k < S; k++) g[k] = 1e30f;
    int bj0 = ny, bj1 = -1, bi0 = nx, bi1 = -1;
    for (int64_t c = 0; c < N; c++) if (tb[c] & layers) {
        int j = c / nx, i = c % nx;
        if (j < bj0) bj0 = j; if (j > bj1) bj1 = j; if (i < bi0) bi0 = i; if (i > bi1) bi1 = i;
    }
    hn = 0;
    if (bj1 < 0) { free(g); free(prev); free(closed); return 0; }
#define H(j, i) ({ int dj_ = (j) < bj0 ? bj0 - (j) : (j) > bj1 ? (j) - bj1 : 0; int di_ = (i) < bi0 ? bi0 - (i) : (i) > bi1 ? (i) - bi1 : 0; \
                   hw * ((dj_ > di_ ? dj_ : di_) + 0.41421f * (dj_ > di_ ? di_ : dj_)); })
    for (int64_t c = 0; c < N; c++) for (int L = 0; L < 2; L++) if ((ta[c] >> L & 1) && (layers >> L & 1)) {
        int64_t s = ((int64_t)(L * 10 + 8)) * N + c;
        g[s] = 0; prev[s] = -1;
        push(H(c / nx, c % nx), s);
    }
    int64_t goal = -1, n = 0;
    while (hn > 0) {
        item it = pop();
        int64_t s = it.s;
        if (closed[s]) continue;
        closed[s] = 1;
        int64_t c = s % N; int ld = s / N; int L = ld / 10, d = ld % 10;
        int j = c / nx, i = c % nx;
        if (tb[c] >> L & 1) { goal = s; break; }
        if (++n > limit) break;
        float gs = g[s];
        uint8_t here = mk[L][c], here2 = m2[L][c];
        for (int k = 0; k < 8; k++) {
            int jj = j + DJ[k], ii = i + DI[k];
            if (jj < 0 || jj >= ny || ii < 0 || ii >= nx) continue;
            int64_t cc = (int64_t)jj * nx + ii;
            if (tr[L][cc]) continue;
            if (!(mk[L][cc] >> k & 1) || !(here >> k & 1)) continue;
            int diag = DJ[k] && DI[k];
            if (diag && (tr[L][(int64_t)j * nx + ii] || tr[L][(int64_t)jj * nx + i])) continue;
            float t = 0;
            if (d < 8 && d != k) { int a = abs(k - d); if (8 - a < a) a = 8 - a; t = turn * (1 + a); }
            float sc = (!(m2[L][cc] >> k & 1) || !(here2 >> k & 1)) ? 4.0f : 1.0f;     /* not at a right angle */
            float nc = gs + (diag ? 1.41421f : 1.0f) * cost[L][cc] * sc + t;
            int64_t ns = ((int64_t)(L * 10 + k)) * N + cc;
            if (nc < g[ns]) { g[ns] = nc; prev[ns] = s; push(nc + H(jj, ii), ns); }
        }
        if (layers == 3 && !vb[c] && d != 9) {
            int L2 = 1 - L;
            if (!tr[L2][c] && mk[L2][c] == 255 && here == 255) {
                float nc = gs + vc[c];
                int64_t ns = ((int64_t)(L2 * 10 + 9)) * N + c;
                if (nc < g[ns]) { g[ns] = nc; prev[ns] = s; push(nc + H(j, i), ns); }
            }
        }
    }
    *nstates = n;
    int64_t len = 0;
    if (goal >= 0) {
        for (int64_t s = goal; s >= 0; s = prev[s]) { if (len >= omax) { len = -1; break; } out[len++] = s; }
    }
    free(g); free(prev); free(closed); free(heap); heap = NULL; hcap = 0; hn = 0;
    return len;
}
