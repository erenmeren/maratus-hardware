/* The heat policy of hardware/firmware-reference/revd_thermal.h, one sample per second. Temperatures in C; dock null: not on the Dock. */
const Guard = (() => {
  const RUN = 0, REDUCE = 1, HOT = 2, HOLD = 3, DIM = .4, K = { hold: 95, hot: 90, dock: 70, reduce: 85, run: 80, back: 70, dockBack: 44 };
  const start = () => ({ mode: RUN, cool: 0 });
  function sample(s, chip, dock) {
    const docked = dock != null;
    if (chip >= K.hold) { s.mode = HOLD; s.cool = 0; return s.mode; }
    if (chip >= K.hot || (docked && dock >= K.dock)) { if (s.mode < HOT) s.mode = HOT; s.cool = 0; return s.mode; }
    if (chip >= K.reduce) { if (s.mode === RUN) s.mode = REDUCE; s.cool = 0; return s.mode; }
    const cool = s.mode === HOT ? chip < (docked ? K.back : K.run) && (!docked || dock < K.dockBack) : chip < K.run;
    if (s.mode === RUN || !cool) { s.cool = 0; return s.mode; }
    if (++s.cool >= (s.mode === HOLD ? 600 : s.mode === HOT ? 300 : 20)) { s.mode--; s.cool = 0; }
    return s.mode;
  }
  return { RUN, REDUCE, HOT, HOLD, DIM, K, start, sample };
})();
if (typeof module !== 'undefined') module.exports = { Guard };
