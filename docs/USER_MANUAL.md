# CHRONOS — user manual

## 1. Before you start

1. Open `CHRONOS.circ` in Logisim-Evolution 5.0.0.
2. Check **Simulate ▸ Auto-Tick Frequency** is **64 Hz** (the file is saved at 64 Hz and Logisim
   normally selects it for you; this gives the 32 Hz clock = real seconds).
3. **Simulate ▸ Auto-Tick Enabled** (Ctrl+K).
4. Choose the **hand / poke tool** (top-left of the toolbar). Click a button to press it, and click a
   switch to flip it between 0 and 1.

At power-on the display shows **`CL 12:00:00 A`**: CLOCK mode, midnight, 12-hour format.
**RESET ALL** (red, top left) returns everything to this state.

## 2. The panel at a glance

| Part | What it shows |
|---|---|
| **Legend** (two letters, left) | Which function is on screen: `CL` clock, `AL` alarm, `St` stopwatch, `Cd` timer |
| **Main digits** `HH:MM:SS` | The selected function. In 12-hour mode a leading 0 in the hours is left blank |
| **Tenths digit** (after the seconds) | Stopwatch tenths of a second (blank in other modes) |
| **A/P digit** (right) | `A` = AM, `P` = PM in 12-hour mode (blank in 24-hour mode and for timers) |
| **Colons** | Blink once a second in CLOCK mode (heartbeat); steady while setting and in the other modes |
| **Background timer** (small display) | The timer while it is active, or the stopwatch while it runs — visible from any mode. Shows MM:SS, or HH:MM once over an hour |
| **Status lights** | ERROR, 24-HOUR, SETTING CLOCK, the mode lights, ARMED / RINGING / MISSED, stopwatch RUNNING / SPLIT HELD, timer RUNNING / PAUSED / DONE |

**Golden rule:** *you can only edit what is on screen, but you can start, stop, reset or dismiss
anything from any screen.* Every function keeps running when you look at another one.

## 3. Choosing what to show

Press **CLOCK**, **ALARM**, **STOPWATCH** or **TIMER** (the "SHOW:" row). The light under the
button and the two-letter legend confirm the mode. Changing mode never starts, stops or resets
anything.

## 4. Setting the clock

1. Turn **SET** on (switch in the CLOCK group). The seconds stop and SETTING CLOCK lights.
   SET freezes the seconds where they are, so if the clock has been running they are not 00:
   press **RESET ALL** now (the clock clears to `12:00:00 A` and stays frozen because SET is on),
   or bring the seconds to 00 with the seconds-units +1 key.
2. In CLOCK mode, press a **+1** key above a digit to add one to that digit.
   * Digits wrap without carrying (e.g. minutes units 9 → 0 does not change the tens).
   * Hours can never show 24–29: units wrap 3 → 0 when the tens is 2. If tens goes 1 → 2 while
     units ≥ 4, the units become 0.
   * **Hold** a +1 key for half a second to make it repeat (8 steps per second).
3. Set a time a few seconds ahead, then turn **SET** off exactly when your reference clock reaches
   it. The clock restarts on a full second.

Pressing +1 in CLOCK mode **without** SET is refused (ERROR flashes for 1 s), so the time can't be
knocked by accident.

## 5. 12-hour / 24-hour

Flip the **24-HOUR** switch. Only the display changes; the clock itself always runs in 24-hour time,
so switching can never disturb it. Midnight is `12:00:00 A`, noon is `12:00:00 P`.

## 6. Alarm

1. Press **ALARM**. The display shows the alarm time (`AL`).
2. Set it with the **+1** keys, or press **COPY TIME** first to start from the current time and
   then adjust.
3. Turn **ALARM ON**. The ARMED light comes on.
4. When the clock reaches the alarm time, **RINGING** flashes at 2 Hz, in whatever mode you are in.
5. Stop it with **DISMISS** (works in any mode), by turning ALARM ON off, or by doing nothing: it
   stops by itself after exactly **30 seconds** and the **MISSED** light stays on. DISMISS also
   clears MISSED.
6. It will not ring again while the clock is still showing the alarm time.

## 7. Stopwatch

| Key | Action |
|---|---|
| START/STOP | Start; press again to stop; again to continue |
| SPLIT | Freeze the display while timing continues underneath (SPLIT HELD lights); press again to return to the live time |
| RESET | Stop and clear to 00:00:00.0 |

Range 00:00:00.0 – 99:59:59.9. The first tenth starts from zero after RESET, and STOP/START keeps
the fraction of a second, so the total is exact.

## 8. Timer (countdown)

1. Press **TIMER**. While the timer is idle, set the duration with the **+1** keys (up to 99:59:59).
2. **START/PAUSE** starts it (RUNNING). Press again to pause (PAUSED) and again to resume. Pausing
   keeps the fraction of a second.
3. In the last 10 seconds the digits flash.
4. At 00:00:00 it stops by itself and **DONE** flashes at 4 Hz (a different rate from the alarm, so
   you can tell them apart). It never goes below zero.
5. **RESET** clears DONE and reloads the duration you set (preset memory). START after DONE runs
   the same duration again.

ERROR flashes if you try to edit the timer while it is running or paused, or press START with
00:00:00 set.

## 9. What the ERROR light means

It lights for 1 second when a key press is refused:
- +1 in CLOCK mode without SET;
- +1 in STOPWATCH mode;
- +1 on a timer that isn't idle;
- START on an empty timer;
- COPY TIME outside ALARM mode.

## 10. Demonstration script (the required sequence)

Example recording time **14:23:00** (adjust the numbers to your real time). Steps 1–8 must take
less than 2 min 30 s.

| Step | Do this | You should see |
|---|---|---|
| 1 | Turn SET on and press RESET ALL. +1 keys: hours tens ×1, hours units ×4, minutes tens ×2, minutes units ×3. Turn SET off when the real time is 14:23:00 | ` 2:23:00 P`, then counting |
| 2 | Turn 24-HOUR on … then off | `14:23:xx`, then ` 2:23:xx P` |
| 3 | Press ALARM, COPY TIME, then +1 on minutes units / seconds tens / seconds units until it reads 14:25:30 (= start + 2:30). Turn ALARM ON | `AL  2:25:30 P`, ARMED lit |
| 4 | Press STOPWATCH, then START/STOP | Stopwatch counting, RUNNING lit |
| 5 | At 10.0 s press START/STOP | `00:00:10.0` |
| 6 | Press TIMER; +1 minutes units ×1, seconds units ×5 | `Cd 00:01:05` |
| 7 | START/PAUSE; wait ~15 s | Counting down, RUNNING lit |
| 8 | Press CLOCK | The clock; the background timer keeps counting down in the small display |
| 9 | Wait in CLOCK mode | 1 min 05 s after step 7 the countdown reaches zero: DONE flashes (4 Hz), small display `00:00`. If you started the timer within 1:25 of setting the clock, this happens before the alarm |
| 10 | At 14:25:30 | RINGING flashes (2 Hz) |
| 11 | After ~10 s press DISMISS | RINGING stops; **DONE keeps flashing** (independent) |
| 12 | Press TIMER | `Cd 00:00:00`, DONE flashing |

Talking point: at step 11 the alarm and the timer are separate circuits with separate lights and
separate acknowledge keys, so dismissing one cannot affect the other.

## 11. Troubleshooting

| Symptom | Fix |
|---|---|
| Nothing moves | Auto-tick is off: Simulate ▸ Auto-Tick Enabled (Ctrl+K) |
| Seconds run fast or slow | Tick frequency isn't 64 Hz (check Simulate ▸ Auto-Tick Frequency) |
| A button seems ignored | Use the hand tool. Check the ERROR light: the press may have been refused (see section 9) |
| Clock frozen, SETTING CLOCK lit | SET is still on |
| Alarm didn't ring | ALARM ON off? SET on at the alarm time? Alarm time already passed today? |
