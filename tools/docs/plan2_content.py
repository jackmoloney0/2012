"""Plain-language instructions for the CHRONOS 2.0 two-person plan (one entry per work item)."""

# what to do for each circuit: (from_lab4 or None, [steps])
DO = {
    'KICKOFF': (None, [
        'Both: install **Logisim-Evolution 5.0.0** (the version your Lab 4 file uses) and get this repository '
        '(`CHRONOS.circ`, `tests/vectors/`, `CHRONOS_Documentation/`).',
        'Decide who is **A** (keeps the master file) and who is **B**. Write your names on the cover.',
        'A: open `original/Lab4.circ` → **File ▸ Save As…** `CHRONOS_master.circ` → open `main` → **Edit ▸ Select All** '
        '→ Delete (your Lab 4 panel stays safe in `Lab4.circ`).',
        'A: with `main` on screen choose **Simulate ▸ Auto-Tick Frequency ▸ 64.0 Hz**, then **File ▸ Save**.',
        'Read the “Team rules” page together. Open the reference `CHRONOS.circ` in a second window to compare.']),
    'MOD10_Counter': ('Your Lab 4 `MOD10_Counter`: 4 T flip-flops and the count gates T1 = EN·Q0·Q3′, '
                      'T2 = EN·Q0·Q1, T3 = EN·Q0·(Q3 + Q1·Q2). The equations stay exactly the same.', [
        'Open `MOD10_Counter`, **Edit ▸ Select All**, Delete (the circuit keeps its name).',
        'Pins top to bottom: inputs `CLK`, `EN`, `RST`, `LOAD`, `D` (4 bits); outputs `Q` (4 bits), `CO`. '
        'Every pin gets a short wire and a tunnel with the same name.',
        'Rebuild the Lab 4 count gates with tunnels; call their outputs `TC1`–`TC3` (bit 0 uses `EN`).',
        'Load column for each bit: XOR(Qi, Di), AND(nLOAD, TCi), AND(LOAD, DIFFi), OR → `Ti`. Build bit 0, '
        'copy it 3 times, rename the tunnels.',
        'Four T flip-flops on `CLK` and `RST`; a splitter joins Q0–Q3 into `Q`; `CO` = EN·Q3·Q0.',
        'One drives the mouse, the other reads Guide 02 aloud and checks every name. Swap halfway.']),
    'MOD6_Counter': ('Your Lab 4 `MOD6_Counter`: T1 = EN·Q0·Q2′, T2 = EN·Q0·(Q1 + Q2).', [
        'Empty `MOD6_Counter`; copy everything from `MOD10_Counter` (Select All, Copy) and paste it in.',
        'Delete bit 3, put in the MOD6 count gates, `CO` = EN·Q2·Q0, tie Q bit 3 to a 0 constant (`ZERO_HI`).']),
    'MOD3_Counter': ('Your Lab 4 `MOD3_Counter`: T0 = EN·Q1′, T1 = EN·(Q0 + Q1).', [
        'Same copy trick with 2 flip-flops; `CO` = EN·Q1; Q bits 2–3 from `ZERO_HI`.']),
    'MOD32_Prescaler': (None, [
        '**Project ▸ Add Circuit…** `MOD32_Prescaler`: 5 T flip-flops counting 0–31 (each TCi = EN and all lower bits).',
        '`CO` = EN·(Q = 31) for exactly one clock. Synchronous clear: Ti = CLR′·TCi + CLR·Qi.']),
    'MOD10_Down': (None, [
        'New circuit; paste a copy of `MOD10_Counter`. Change only the count gates: '
        'T1 = EN·Q0′·(Q1+Q2+Q3), T2 = EN·Q0′·Q1′·(Q2+Q3), T3 = EN·Q0′·Q1′·Q2′.',
        'Rename the output `CO` to `BO` = EN·(Q = 0) (borrow).']),
    'MOD6_Down': (None, [
        'Paste a copy of your new `MOD10_Down` (not `MOD6_Counter` — A is rebuilding that right now), delete bit 3 '
        'and tie Q bit 3 to `ZERO_HI`.',
        'Count gates: T1 = EN·Q0′·(Q1+Q2), T2 = EN·Q0′·Q1′; `BO` = EN·Q0′·Q1′·Q2′.']),
    'KEY_SYNC': (None, [
        'Two D flip-flops in a row (`BTN` → `S` → `PREV`) and one AND: `P` = S·PREV′ (use the second flip-flop’s '
        'Q′ output). One clean one-clock pulse per press.']),
    'TIMEBASE': (None, [
        'One `MOD32_Prescaler` running all the time (EN = 1, CLR = 0).',
        '`BLINK_2HZ` = Q3′, `BLINK_4HZ` = Q2′, `CE_8HZ` = Q0·Q1.']),
    'ERROR_LIGHT': (None, [
        'D flip-flop `ERR_LED`: set by `ERR_KEY` or `ERR_CD`, kept until a `MOD32_Prescaler` (EN = ERR_LED, '
        'CLR = new error) gives its carry after 1 s.']),
    'MODE_CONTROL': (None, [
        'Encode the four mode keys into 2 bits; two T flip-flops hold the mode (00 clock, 01 alarm, 10 stopwatch, '
        '11 timer); four ANDs decode `M_CLOCK`, `M_ALARM`, `M_SW`, `M_CD`. Power-on = CLOCK.']),
    'INPUT_CONDITIONER': (None, [
        '20 `KEY_SYNC` instances, one per button and switch: build one, copy 19, change labels and tunnels.',
        'Hold-to-repeat: OR the six +1 keys; a `MOD32_Prescaler` (`HOLD_TIMER`) counts 1/8 s steps; after 0.5 s a '
        'held key repeats 8 times a second.']),
    'ALERT_FLASHER': (None, ['Two ANDs: `LED_RING` = RINGING·BLINK_2HZ, `LED_DONE` = CD_DONE·BLINK_4HZ.']),
    'CLOCK_ENGINE': ('Your Lab 4 `main`: six counters HT HU : MT MU : ST SU joined CO → EN. This is that chain.', [
        'Rebuild the chain in `CLOCK_ENGINE` with the new cells (HT = MOD3, HU = MOD10, MT/ST = MOD6, MU/SU = MOD10).',
        'Lab 4 tied EN_SU to 1. Now `EN_SU` = TICK from a `MOD32_Prescaler` (CLR = SET): 32 Hz → one tick per second.',
        'Block carries while SET is on and add the six +1 keys (`UPC_`).',
        'Lab 4 reset the hours at 24. Replace that with the synchronous `WRAP` load (23:59:59 → 00:00:00) plus the '
        '`FIX1`/`FIX10` hour rules. `HEART` = PQ4′ blinks the colon.']),
    'ALARM_ENGINE': (None, [
        'Six alarm counters moved only by +1 keys (`UPA_`); `COPY_A` loads the clock time into all six.',
        'One 24-bit Comparator: ALM = TIME. Ring on the **rising edge** only (MPREV flip-flop).',
        'RINGING flip-flop; stops on DISMISS, ALARM ON off, SET on, or a 30-second timeout (MOD10 + MOD3) which lights MISSED.']),
    'STOPWATCH_ENGINE': (None, [
        'RUN flip-flop toggled by START/STOP; own `MOD32_Prescaler` (EN = RUN, CLR = RESET).',
        'Tenths = prescaler states 2, 5, 8, 11, 15 (exactly 10 per second). Seven counters W_T … W_HT chained CO → EN.',
        'SPLIT: a 28-bit Register + 2-input MUX shows the frozen time while counting carries on.']),
    'COUNTDOWN_ENGINE': (None, [
        'Six preset up-counters (set with `UPT_` keys while idle) and six down-counters (MOD10_Down / MOD6_Down) '
        'chained by borrow.',
        'RUN, PAUSED, DONE flip-flops. Idle: the count copies the preset. Stops at 00:00:00 (`EN_CSU` = CE·ZERO_CD′). '
        'RESET reloads the preset. `WARN` in the last 10 s.']),
    'HOUR12_CONVERTER': (None, [
        'Pure gates: decode the hour (00, 01–11, 12, 13–19, 20–21, 22–23); a Subtractor makes HU − 2, an OR with 8 '
        'makes HU + 8, a 4-input MUX picks the units; `PM` flag.']),
    'DISPLAY_CONTROLLER': (None, [
        'Part 1: one 4-input 24-bit MUX picks TIME / ALM / SW / CD with `MODE`; HOUR12 + two MUXes for the 12-hour '
        'view; the blanking gates.',
        'Part 2: seven 4-bit Controlled Buffers (control 0 = blank digit), colon, A/P and legend MUXes with 7-bit '
        'glyph constants (A 0x77, C 0x39, L 0x38, S 0x6D, t 0x78, d 0x5E, P 0x73), picture-in-picture.']),
    'KEY_ROUTER': (None, [
        '+1 keys go only to the function on screen: CLOCK needs SET, ALARM always, TIMER only when idle (`CD_IDLE`).',
        '18 ANDs make `UPC_`, `UPA_`, `UPT_`; refused presses and COPY outside ALARM give `ERR_KEY`.']),
    'main': ('Your Lab 4 panel was cleared from `main` in session 1; this is its replacement.', [
        'Part 1: Clock component (Label `CLK_32HZ`) and RESET ALL; 2 seven-segment legends, 7 hex digits, 4 colon '
        'LEDs, the A/P display, status lights — each joined to a tunnel named as in Guide 10.',
        'Part 2: mode keys and the CLOCK / ALARM / STOPWATCH / TIMER clusters (buttons, 3 switches = input pins, '
        'LEDs). Leave room on the right for the core.']),
    'CHRONOS_CORE': (None, [
        'A drives, B checks names: 56 pins (22 in, 34 out); place the 11 blocks in three columns; every block pin '
        'gets a tunnel with the same name (the few renames are listed in Guide 10, e.g. STOPWATCH SS → `P_SW_SS`).',
        'Then B places `CHRONOS_CORE` in `main` (Label `CORE`) and joins all 56 pins to the panel tunnels.']),
    'POWERON': (None, ['**Ctrl+K** (Auto-Tick Enabled). The panel must show `CL 12:00:00 A` and the seconds count.']),
    'VERIFY': (None, [
        'Run every test vector on the master (Guide 11 lists them all with the numbers you must see).',
        'Do the 12-step demonstration twice with a real clock beside you (steps 1–8 under 2 min 30 s).',
        'Something wrong? The owner fixes it in their file, re-tests, and A merges it with **Replace existing circuit** '
        'for that one circuit.']),
}

MERGES = {
    'M1': (['MOD10_Down', 'MOD6_Down', 'KEY_SYNC'], 'Skip: main, MOD10_Counter'),
    'M2': (['INPUT_CONDITIONER', 'ALERT_FLASHER'], 'Skip: everything that already exists'),
    'M3': (['ALARM_ENGINE'], 'Skip: the cells it pulls in'),
    'M4': (['COUNTDOWN_ENGINE'], 'Skip: the cells it pulls in'),
    'M5': (['KEY_ROUTER', 'main'], 'main: choose Replace existing circuit (the master’s main is empty). Skip the rest'),
}

RULES = [
    ('One master file', 'A keeps `CHRONOS_master.circ`. B always starts a session from the newest master '
                        '(File ▸ Save As `CHRONOS_B.circ`).'),
    ('Own your circuits', 'Each circuit has one builder (see the timeline). Never edit a circuit your partner owns — ask.'),
    ('Test before you merge', 'Every new circuit passes its test vector (Failed: 0) in its builder’s file first.'),
    ('Merge only what is new', 'In File ▸ Merge… tick only the new circuits. When Logisim says a circuit already '
                               'exists, click **Skip circuit**.'),
    ('Exact names', 'Circuit, pin and tunnel names exactly as in the guides — they are case-sensitive.'),
    ('Back up', 'After every merge A saves a dated copy (`CHRONOS_master_M1.circ` …) and sends the master to B.'),
]
