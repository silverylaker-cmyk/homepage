"""Original score, 120 BPM. One beat = 0.5 s = 6 frames, so cuts, hops and hits all sit on the grid.

Writes two MIDI stems (drums, band), renders them with FluidSynth + FluidR3_GM (MIT licence)
and pumps the band against the kick. Needs: apt-get install fluidsynth fluid-soundfont-gm"""
import os
import random
import struct
import subprocess
import tempfile
import wave

import numpy as np

SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SR, BPB = 44100, .5                                          # seconds per beat
R = random.Random(12)
# channel: (GM program, volume, pan)
CH = {"bass": (0, 33, 112, 64), "slap": (1, 36, 104, 64), "clav": (2, 7, 66, 88), "brass": (3, 61, 96, 58), "mar": (4, 12, 108, 44),
      "lead": (5, 56, 84, 70), "clar": (6, 71, 100, 52), "vib": (7, 11, 96, 76), "pad": (8, 48, 70, 64), "gtr": (10, 27, 104, 40),
      "voice": (11, 52, 118, 64), "harp": (12, 46, 104, 84), "pizz": (13, 45, 104, 48), "tuba": (14, 58, 100, 64), "organ": (15, 16, 62, 84)}
KICK, SNARE, CLAP, HAT, OPEN, CRASH, RIDE, SNAP, TAMB, SHAKE = 36, 38, 39, 42, 46, 49, 51, 37, 54, 70
WOOD, LOWW, CONGA, CONGL, COW, TOM1, TOM2, TOM3 = 76, 77, 63, 64, 56, 50, 47, 43
CHORD = {"C": (48, [60, 64, 67, 72]), "F": (41, [60, 65, 69, 72]), "G": (43, [59, 62, 67, 71]), "Am": (45, [60, 64, 69, 72]), "Dm": (50, [62, 65, 69, 72]),
         "E": (40, [59, 64, 68, 71]), "Em": (40, [59, 64, 67, 71]), "D": (50, [62, 66, 69, 72]), "B": (47, [59, 63, 66, 71]), "Bb": (46, [58, 62, 65, 70]), "A": (45, [57, 61, 64, 69])}

# hooks: (beat, length, note); two-bar phrases
HOOK = [(0, .4, 72), (.5, .4, 76), (1, .4, 79), (1.5, .9, 81), (2.5, .4, 79), (3, .4, 76), (3.5, .4, 72),
        (4, .4, 79), (4.75, .3, 79), (5.5, .4, 81), (6, .4, 79), (6.5, .4, 76), (7, .9, 74)]
HOOK2 = [(0, .4, 77), (.5, .4, 81), (1, .4, 84), (1.5, .9, 86), (2.5, .4, 84), (3, .4, 81), (3.5, .4, 77),
         (4, .4, 83), (4.75, .3, 83), (5.5, .4, 86), (6, .9, 83), (7, .4, 79), (7.5, .4, 83)]
HOOK3 = [(0, .9, 84), (1, .4, 79), (1.5, .4, 76), (2, .4, 79), (2.5, .9, 81), (3.5, .4, 79), (4, .4, 77), (4.5, .4, 76), (5, .4, 74), (5.5, .4, 76), (6, 1.5, 72)]
SNEAK = [(0, .3, 57), (.5, .3, 60), (1, .3, 64), (1.5, .3, 63), (2, .7, 64), (3, .3, 60), (3.5, .3, 57), (4, .3, 56), (4.5, .3, 59), (5, .3, 64), (5.5, .3, 62), (6, 1, 59)]
SURF = [(0, .5, 64), (.5, .5, 64), (1, .5, 67), (1.5, .5, 69), (2, .5, 71), (2.5, .5, 71), (3, .5, 74), (3.5, .5, 71),
        (4, .5, 69), (4.5, .5, 69), (5, .5, 67), (5.5, .5, 66), (6, .5, 64), (6.5, .5, 62), (7, 1, 64)]


class Score:
    def __init__(self):
        self.band, self.drum = [], []

    def n(self, inst, sec, length, note, vel=92):
        """length in beats"""
        v = max(1, min(127, int(vel + R.uniform(-5, 5))))
        self.band.append((sec, length * BPB, CH[inst][0], note, v))

    def d(self, sec, note, vel=96):
        self.drum.append((sec, .1, 9, note, max(1, min(127, int(vel + R.uniform(-6, 6))))))

    def chord(self, inst, sec, length, name, vel=88, up=0):
        for m in CHORD[name][1]:
            self.n(inst, sec, length, m + up, vel)

    def phrase(self, inst, t0, t1, notes, vel=94, up=0, loop=8):
        b0 = 0
        while t0 + b0 * BPB < t1 - 1e-6:
            for b, l, m in notes:
                t = t0 + (b0 + b) * BPB
                if t < t1 - .02:
                    self.n(inst, t, l, m + up, vel)
            b0 += loop

    # ---------------------------------------------------------------- grooves
    def beat(self, t0, t1, style, vel=1.0):
        """Drum pattern on a 16-step bar that starts at t0."""
        P = {"funk": {KICK: "x..x..x.x..x....", SNARE: "....x.......x..x", HAT: "x.xxx.xxx.xxx.xx", CLAP: "....x.......x...", TAMB: "..x...x...x...x."},
             "light": {KICK: "x.......x.......", SNAP: "....x.......x...", SHAKE: "x.xxx.xxx.xxx.xx"},
             "sneak": {KICK: "x.......x.....x.", SNAP: "....x.......x...", WOOD: "..x..x....x..x..", LOWW: "x.....x.x......."},
             "disco": {KICK: "x...x...x...x...", SNARE: "....x.......x...", CLAP: "....x.......x...", HAT: "x.x.x.x.x.x.x.x.", OPEN: "..x...x...x...x.", COW: "x..x..x...x.x..."},
             "surf": {KICK: "x.....x.x.....x.", SNARE: "....x.x.....x...", RIDE: "x.x.x.x.x.x.x.x.", TAMB: "....x.......x..."},
             "ska": {KICK: "x.......x.......", SNARE: "....x.......x...", HAT: "..x...x...x...x.", CONGA: "x..x....x..x....", CONGL: "......x.......xx"},
             "dnb": {KICK: "x.........x.....", SNARE: "....x..x.x..x..x", HAT: "xxxxxxxxxxxxxxxx", TAMB: "..x...x...x...x."},
             "dream": {KICK: "x.........x.....", SNAP: "........x.......", SHAKE: "..x...x...x...x."}}[style]
        base = {KICK: 112, SNARE: 104, CLAP: 84, HAT: 66, OPEN: 62, TAMB: 52, SNAP: 84, SHAKE: 62, WOOD: 74, LOWW: 78, COW: 46, RIDE: 74, CONGA: 80, CONGL: 84}
        i = 0
        while t0 + i * BPB / 4 < t1 - 1e-6:
            for k, p in P.items():
                if p[i % 16] == "x":
                    self.d(t0 + i * BPB / 4, k, base[k] * vel * (1 if i % 4 == 0 else .86))
            i += 1

    def bass(self, t0, t1, chords, style="funk", inst="bass", vel=100):
        pat = {"funk": [(0, .5, 0), (.75, .2, 0), (1.5, .4, 12), (2, .4, 7), (2.75, .2, 7), (3, .4, 10), (3.5, .4, 12)],
               "walk": [(0, .8, 0), (1, .8, 4), (2, .8, 7), (3, .8, 9)],
               "disco": [(b * .5, .4, 12 * (b % 2)) for b in range(8)],
               "surf": [(0, .45, 0), (.5, .45, 0), (1, .45, 7), (1.5, .45, 0), (2, .45, 0), (2.5, .45, 0), (3, .45, 7), (3.5, .45, 10)],
               "ska": [(0, .7, 0), (1, .4, 4), (1.5, .4, 7), (2, .7, 9), (3, .7, 7)],
               "dnb": [(0, 1.2, 0), (1.5, .4, 0), (2, .9, -2), (3, .9, 3)],
               "sneak": [(0, .4, 0), (1.5, .3, 0), (2, .4, 7), (3.5, .3, 6)]}[style]
        k = 0
        while t0 + k * 4 * BPB < t1 - 1e-6:
            root = CHORD[chords[k % len(chords)]][0]
            root = root if root < 46 else root - 12
            for b, l, o in pat:
                t = t0 + (k * 4 + b) * BPB
                if t < t1 - .02:
                    self.n(inst, t, l, root + (o if chords[k % len(chords)][-1] != "m" or o != 4 else 3), vel)
            k += 1

    def comp(self, inst, t0, t1, chords, pattern, vel=78, length=.25, up=0):
        """Chord stabs on a 16-step bar."""
        i = 0
        while t0 + i * BPB / 4 < t1 - 1e-6:
            if pattern[i % len(pattern)] == "x":
                self.chord(inst, t0 + i * BPB / 4, length, chords[(i // 16) % len(chords)], vel, up)
            i += 1

    def stab(self, t, name="C", vel=116, length=.5, crash=True):
        for i in ("brass", "lead", "pizz"):
            self.chord(i, t, length, name, vel, 0 if i != "lead" else 12)
        self.n("tuba", t, length, CHORD[name][0] - 12 * (CHORD[name][0] > 45), vel)
        self.d(t, KICK, 122)
        self.d(t, SNARE, 112)
        if crash:
            self.d(t, CRASH, 112)

    def fill(self, t0, t1, kind="toms"):
        n = round((t1 - t0) / (BPB / 4))
        for i in range(n):
            q = i / max(1, n - 1)
            if kind == "roll":
                self.d(t0 + i * BPB / 4, SNARE, 46 + 72 * q)
            else:
                self.d(t0 + i * BPB / 4, (SNARE, TOM1, TOM2, TOM3)[min(3, int(q * 4))], 86 + 30 * q)

    def run(self, inst, t0, notes, stepb=.25, vel=92, length=.4):
        for i, m in enumerate(notes):
            self.n(inst, t0 + i * stepb * BPB, length, m, vel)


def compose(S, end):
    """S: shot -> start second (every section below begins exactly where its shot begins)."""
    s = Score()
    FUNK, VAR = ["C", "C", "F", "G"], ["Am", "F", "C", "G"]
    CL = "..x...x..x....x."
    # title: letters pop in on eighth notes, then the groove winds up
    t = S["s0_title"]
    s.beat(t, t + 4, "light", .9)
    s.run("mar", t + .5, [60, 64, 67, 72, 76, 79], .5, 104)
    s.phrase("mar", t + 2, t + 4, HOOK[:7], 100, loop=99)
    s.bass(t + 2, t + 4, ["C"], "walk", "pizz")
    s.chord("brass", t + 3.5, .4, "G", 90)
    s.d(t + .5, CRASH, 70)
    # the sleeping giant, the reveal
    t = S["s1_wide"]
    s.beat(t, t + 4, "light")
    s.bass(t, t + 4, ["Am", "F"], "walk", "pizz", 104)
    s.phrase("clar", t, t + 4, SNEAK, 100, 12)
    r = S["s1_reveal"]
    s.stab(r + 1.0, "G", 118, .8)
    s.fill(r + 1.5, r + 3, "roll")
    s.run("harp", r + 2, [67, 71, 74, 77, 79, 83, 86, 89], .25)
    # climbing the ear: main groove
    t, e = S["s2_climb"], S["s2_rappel"]
    s.d(t, CRASH, 108)
    s.beat(t, e, "funk")
    s.bass(t, e + 2, FUNK, "funk", "slap", 104)
    s.comp("clav", t, e, FUNK, CL, 84)
    s.phrase("mar", t, t + 4, HOOK, 108)
    s.phrase("lead", t, t + 4, HOOK, 74)
    s.phrase("mar", t + 4, e, HOOK2[:7], 108, loop=99)
    s.phrase("brass", t + 4, e, HOOK2[:7], 88, loop=99)
    s.stab(S["s2_summit"], "F", 112, .4)
    # rappel: bounce, bounce, bounce, bounce, swing... and in
    s.beat(e, e + 2, "funk", .9)
    s.run("mar", e, [84, 79, 76, 72], 1, 108)
    s.run("pizz", e, [72, 67, 64, 60], 1, 112)
    s.run("clar", e + 2, [60, 62, 64, 65, 67, 69, 71, 72], .125, 90, .2)
    s.stab(e + 2.5, "G", 108, .3, False)
    s.run("mar", e + 2.5, [84, 83, 81, 79, 77, 76, 74, 72, 71, 69, 67, 65], .25, 92)
    # dark canal: sneaking, digging, breakthrough
    t, dg, bu = S["s3_walk"], S["s3_dig"], S["s3_burst"]
    s.beat(t, dg, "sneak")
    s.bass(t, bu + .5, ["Am", "E", "Am", "E"], "sneak", "bass", 106)
    s.phrase("clar", t, bu + .5, SNEAK, 104)
    s.phrase("pizz", t + 0, bu + .5, SNEAK, 84, 12)
    s.beat(dg, bu, "sneak")
    for i in range(1, 9):
        s.d(dg + i * .5 - .5, KICK, 100)
        s.d(dg + i * .5, SNARE, 90 + 3 * i)
        s.d(dg + i * .5, TOM3, 100)
    s.fill(bu, bu + 1, "roll")
    s.run("brass", bu, [57, 59, 60, 62, 64, 65, 67, 68], .25, 96, .22)
    s.stab(bu + 1, "C", 124, .8)
    s.beat(bu + 1, bu + 3, "funk")
    s.bass(bu + 1, bu + 3, ["C"], "funk", "slap", 106)
    s.phrase("brass", bu + 1, bu + 3, HOOK[:7], 98, loop=99)
    s.phrase("mar", bu + 1, bu + 3, HOOK[:7], 104, 12, loop=99)
    # eardrum: footsteps, boom boom, an idea
    t = S["s4_knock"]
    s.beat(t, t + 1.5, "light")
    s.bass(t, t + 1.5, ["Am"], "walk", "pizz", 108)
    for h in (2.0, 2.5):
        for m in (TOM3, KICK, 41):
            s.d(t + h, m, 122)
        s.n("tuba", t + h, .8, 33, 116)
    s.run("vib", t + 3, [76, 81, 88], .25, 106, 1.2)
    s.d(t + 3.0, 81, 90)
    # drawing the door: a rising chord per stroke, the door appears on beat 7
    t = S["s4_draw"]
    for i, c in enumerate(["C", "Dm", "Em", "F"]):
        h = t + .5 + i * .5
        s.d(h, SNAP, 104)
        s.d(h, KICK, 84)
        s.run("harp", h, [m + 12 for m in CHORD[c][1]] + [CHORD[c][1][0] + 24], .19, 100)
        s.chord("pizz", h, .4, c, 92)
        s.chord("pad", h, 1, c, 66 + 8 * i)
        s.n("bass", h, .8, CHORD[c][0] if CHORD[c][0] < 46 else CHORD[c][0] - 12, 98)
    s.fill(t + 2.5, t + 3, "roll")
    s.stab(t + 3, "C", 120, 1.0)
    s.run("vib", t + 3, [84, 88, 91, 96, 100, 103], .25, 104, 1)
    s.beat(t + 3, t + 4, "disco")
    # through the door
    t = S["s4_enter"]
    s.beat(t, t + 3.5, "funk", .85)
    s.bass(t, t + 3.5, ["F", "G"], "funk", "slap", 98)
    s.comp("clav", t, t + 3.5, ["F", "G"], CL, 78)
    s.chord("pad", t + .5, 3, "F", 74)
    s.phrase("clar", t + 2, t + 3.5, HOOK[:6], 96, 7, loop=99)
    s.phrase("mar", t + 2, t + 3.5, HOOK[:6], 96, 7, loop=99)
    s.d(t + 3.5, KICK, 120)
    s.fill(t + 3.5, t + 4)
    # ossicles: groove again, walking up the bones
    t, w = S["s5_malleus"], S["s5_window"]
    s.d(t, CRASH, 108)
    s.beat(t, w, "funk")
    s.bass(t, w, VAR, "funk", "slap", 104)
    s.comp("clav", t, w, VAR, CL, 84)
    s.comp("organ", t, w, VAR, "x.......x.......", 60, .5)
    s.phrase("mar", t, w, [(b, l, m) for b, l, m in HOOK3] + [(b + 8, l, m) for b, l, m in HOOK], 108, loop=16)
    s.phrase("lead", t + 4, w, HOOK, 78)
    s.stab(S["s5_incus"] + 1.5, "C", 104, .3, False)
    s.fill(w - .5, w)
    # oval window: heave, heave, open, dive
    for h, c in ((.5, "Em"), (1.0, "F")):
        s.stab(w + h, c, 100, .35, False)
    s.fill(w + 1.0, w + 1.5, "roll")
    s.stab(w + 1.5, "G", 114, .5)
    s.run("harp", w + 1.5, [55, 59, 62, 65, 67, 71, 74, 77, 79, 83, 86, 89], .125, 100)
    s.beat(w + 1.5, w + 2.5, "disco", .8)
    s.run("vib", w + 2.5, [96, 91, 88, 84, 79, 76, 72, 67], .25, 100, .8)
    s.chord("pad", w + 2.5, 3, "F", 76)
    s.d(w + 3.5, KICK, 120)
    s.d(w + 3.5, LOWW, 118)
    # cochlea: underwater half-time, then the concert
    t, c = S["s6_arrive"], S["s6_concert"]
    s.beat(t, c, "dream")
    for i in range(16):
        ch = CHORD["F" if i < 8 else "Am"][1]
        s.n("vib", t + i * .25, 1.2, ch[(0, 2, 1, 3)[i % 4]] + 12, 88)
    s.chord("pad", t, 4, "F", 78)
    s.chord("pad", t + 2, 4, "Am", 78)
    s.n("bass", t, 3, 41, 96)
    s.n("bass", t + 2, 3, 45, 96)
    s.stab(t + 2, "Am", 84, .4, False)
    s.fill(c + .5, c + 2, "roll")
    s.chord("voice", c, 4, "G", 88)
    s.run("vib", c + .5, [67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86], .25, 96)
    s.stab(c + 2, "C", 118, .6)
    s.beat(c + 2, c + 6, "disco")
    s.bass(c + 2, c + 6, ["C", "G"], "disco", "slap", 104)
    s.comp("clav", c + 2, c + 6, ["C", "G"], "..x...x...x...x.", 84)
    s.phrase("brass", c + 2, c + 6, HOOK, 96)
    s.phrase("mar", c + 2, c + 6, HOOK, 106, 12)
    s.chord("voice", c + 2, 3.8, "C", 80)
    s.chord("voice", c + 4, 3.8, "G", 80)
    # nose: riding the wind, the big sniff
    t = S["n1_nose"]
    s.d(t, CRASH, 108)
    s.beat(t, t + 2, "dnb", .82)
    s.bass(t, t + 2, ["Em"], "surf", "bass", 104)
    s.phrase("pizz", t, t + 2, SURF[:8], 104, 12, loop=99)
    s.phrase("clar", t, t + 2, SURF[:8], 96, 12, loop=99)
    s.run("pad", t + 2, range(52, 84, 2), .25, 96, .5)
    s.fill(t + 2, t + 4, "roll")
    for i in range(16):
        s.n("gtr", t + 2 + i * .125, .22, 52 + i, 60 + 3 * i)
    # surfing the cilia: surf rock
    t = S["n2_cilia"]
    s.stab(t, "Em", 116, .4)
    s.beat(t, t + 3.5, "surf")
    s.bass(t, t + 3.5, ["Em", "Em"], "surf", "bass", 110)
    for b, l, m in SURF:                                     # tremolo-picked lead
        if b < 7:
            for q in range(int(l * 4)):
                s.n("gtr", t + (b + q / 4) * BPB, .24, m, 112 if q == 0 else 90)
    s.comp("organ", t, t + 3.5, ["Em", "Em"], "..x...x...x...x.", 76)
    s.run("gtr", t + 3.5, [64, 67, 71, 74, 76, 79, 83, 86], .25, 104)      # airborne
    s.d(t + 3.5, CRASH, 100)
    s.stab(t + 4.5, "A", 118, .4)
    s.beat(t + 4.5, t + 6, "surf")
    s.bass(t + 4.5, t + 6, ["Am"], "surf", "bass", 110)
    for b, l, m in SURF[:6]:
        for q in range(2):
            s.n("gtr", t + 4.5 + (b + q / 4) * BPB, .24, m + 5, 110 if q == 0 else 90)
    s.comp("organ", t + 4.5, t + 6, ["Am"], "..x...x...x...x.", 76)
    for i in range(16):                                      # the tickle: everything trembles upwards
        s.n("pad", t + 6 + i * .125, .3, 64 + i // 2 + (i % 2), 56 + 4 * i)
        s.n("pizz", t + 6 + i * .125, .2, 76 + i // 2 + (i % 2), 50 + 4 * i)
    s.n("clar", t + 6.5, .8, 76, 96)
    s.n("clar", t + 7.25, 1.2, 80, 108)
    # aa-choo! (half a second of silence first)
    t = S["n3_sneeze"]
    s.stab(t + .5, "E", 127, .8)
    s.d(t + .5, 57, 120)
    s.run("mar", t + .75, [100, 97, 95, 92, 88, 85, 83, 80, 76, 73, 71, 68, 64, 61, 59, 56, 52], .25, 104, .3)
    s.run("tuba", t + 1.0, [52, 50, 47, 45, 44, 40], .5, 100, .4)
    s.beat(t + 1, t + 3, "dnb", .75)
    # back up the chin, a flourish on the lip, then a stroll
    t = S["n4_climb"]
    s.beat(t, t + 2.5, "funk", .9)
    s.bass(t, t + 2.5, ["F", "G"], "funk", "slap", 102)
    s.run("mar", t, [60, 62, 64, 65], 1, 110)
    s.run("pizz", t, [72, 74, 76, 77], 1, 106)
    s.run("clar", t + 2, [67, 69, 71, 72], .25, 96, .2)
    s.stab(t + 2.5, "C", 118, .5)
    s.beat(t + 3, t + 5, "ska")
    s.bass(t + 3, t + 5, ["C"], "walk", "tuba", 104)
    s.phrase("clar", t + 3, t + 5, HOOK[:7], 100, loop=99)
    s.phrase("mar", t + 3, t + 5, HOOK[:7], 100, loop=99)
    # mouth: rubbery ska, then the snore takes the call and the band answers
    t = S["m1_mouth"]
    s.beat(t, t + 3, "ska")
    s.bass(t, t + 3, ["F", "C"], "ska", "tuba", 108)
    s.comp("gtr", t, t + 3, ["F", "C"], "..x...x...x...x.", 88, .15)
    s.comp("organ", t, t + 3, ["F", "C"], "..x...x...x...x.", 72, .15)
    s.run("mar", t + 1.0, [77, 81, 84, 89], 1, 110)
    s.run("pizz", t + 1.0, [65, 69, 72, 77], 1, 112)
    for i, c in enumerate(("F", "C")):
        a = t + 3 + 2 * i
        s.beat(a, a + 1, "sneak", .8)                        # breath in: just a tiptoe under the rattle
        s.run("tuba", a, [41, 41, 43, 44], .5, 100, .3)
        s.beat(a + 1, a + 2, "ska")                          # breath out: the answer
        s.comp("gtr", a + 1, a + 2, [c], "..x...x...x...x.", 90, .15)
        s.comp("organ", a + 1, a + 2, [c], "..x...x...x...x.", 74, .15)
        s.run("clar", a + 1, ([84, 81, 77, 81] if i == 0 else [79, 76, 72, 76]), .5, 104, .8)
        s.run("mar", a + 1, ([84, 81, 77, 81] if i == 0 else [79, 76, 72, 76]), .5, 104)
        s.n("bass", a + 1, 1.8, CHORD[c][0] - (12 if c == "C" else 0), 104)
    s.fill(t + 7, t + 8, "roll")
    s.run("brass", t + 7, [60, 62, 64, 65, 67, 69, 71, 73], .25, 96, .22)
    # throat: free fall in drum'n'bass
    t = S["m2_throat"]
    s.stab(t, "Dm", 118, .4)
    s.beat(t, t + 3.5, "dnb")
    s.bass(t, t + 3.5, ["Dm", "Bb"], "dnb", "slap", 110)
    s.comp("brass", t, t + 3.5, ["Dm", "Bb"], "x..x..x...x.....", 88)
    s.run("mar", t, [98, 96, 94, 93, 91, 89, 88, 86, 84, 82, 81, 79, 77, 76, 74, 72, 70, 69, 67, 65, 64, 62, 60, 58, 57, 55, 53, 52], .25, 92, .3)
    s.stab(t + 2.5, "A", 112, .3, False)
    s.run("harp", t + 3, [62, 65, 69, 74, 77, 81, 86, 89], .25, 96)
    # vocal cords: five plucked vowels, then the choir party
    t = S["m3_cords"]
    s.beat(t, t + 3, "light")
    for i, (m, c) in enumerate(zip((60, 62, 64, 67, 69), ("C", "Dm", "C", "G", "F"))):
        h = t + .5 + i * .5
        for o in (0, 12):
            s.n("voice", h, .8, m + o, 124)
        s.n("harp", h, .8, m, 112)
        s.n("harp", h, .8, m + 7, 100)
        s.chord("pizz", h, .3, c, 92)
        s.n("bass", h, .6, CHORD[c][0] if CHORD[c][0] < 46 else CHORD[c][0] - 12, 104)
    s.fill(t + 2.5, t + 3, "roll")
    s.d(t + 3, CRASH, 112)
    s.beat(t + 3, t + 6, "disco")
    s.bass(t + 3, t + 6, ["F", "G"], "disco", "slap", 108)
    s.comp("clav", t + 3, t + 6, ["F", "G"], "..x...x...x...x.", 86)
    s.phrase("brass", t + 3, t + 6, HOOK2, 98)
    s.phrase("voice", t + 3, t + 6, HOOK2, 104, -12)
    s.phrase("mar", t + 3, t + 6, HOOK2, 104)
    s.fill(t + 5.5, t + 6)
    s.stab(t + 6, "C", 125, 1.8)
    s.chord("voice", t + 6, 2.2, "C", 124)
    s.chord("voice", t + 6, 2.2, "C", 112, 12)
    # flight home and curtain call
    t, f = S["s7_launch"], S["s7_end"]
    s.d(t, CRASH, 112)
    s.beat(t, t + 2.5, "funk")
    s.bass(t, t + 2.5, ["F", "G"], "funk", "slap", 106)
    s.phrase("brass", t, t + 2.5, HOOK2, 98)
    s.phrase("mar", t, t + 2.5, HOOK2, 104, 12)
    s.stab(t + 2.5, "G", 118, .5)
    s.d(f, CRASH, 100)
    s.beat(f, f + 3, "disco", .92)
    s.bass(f, f + 3, ["C", "F"], "disco", "slap", 102)
    s.comp("clav", f, f + 3, ["C", "F"], CL, 80)
    s.phrase("mar", f, f + 3, HOOK3, 110)
    s.phrase("brass", f, f + 3, HOOK3, 88)
    s.stab(f + 3, "F", 112, .35, False)                      # cha - cha - cha!
    s.stab(f + 3.5, "G", 116, .35, False)
    s.stab(f + 4, "C", 124, 2.4)
    s.run("harp", f + 4, [72, 76, 79, 84, 88, 91, 96], .25, 96, 2)
    return s


# ------------------------------------------------------------------ rendering
def _var(n):
    out = [n & 127]
    while n > 127:
        n >>= 7
        out.append((n & 127) | 128)
    return bytes(out[::-1])


def _midi(events, path):
    """480 ticks per beat at 120 BPM."""
    ev = []
    for ch, prog, vol, pan in CH.values():
        ev += [(0, 0, bytes([0xC0 | ch, prog])), (0, 0, bytes([0xB0 | ch, 7, vol])), (0, 0, bytes([0xB0 | ch, 10, pan])), (0, 0, bytes([0xB0 | ch, 91, 34]))]
    for t, d, ch, n, v in events:
        a, b = round(t * 960), round((t + d) * 960)
        ev += [(a, 2, bytes([0x90 | ch, n, v])), (max(a + 1, b - 2), 1, bytes([0x80 | ch, n, 0]))]
    ev.sort(key=lambda e: e[:2])
    trk, last = b"\0\xff\x51\x03" + struct.pack(">I", 500000)[1:], 0
    for t, _, m in ev:
        trk += _var(t - last) + m
        last = t
    trk += b"\0\xff\x2f\0"
    open(path, "wb").write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + struct.pack(">I", len(trk)) + trk)


def _synth(events, total):
    with tempfile.TemporaryDirectory() as d:
        _midi(events, d + "/a.mid")
        subprocess.run(["fluidsynth", "-ni", "-g", ".55", "-r", str(SR), "-F", d + "/a.wav", SF2, d + "/a.mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with wave.open(d + "/a.wav") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768
    out = np.zeros((int(SR * total), 2))
    n = min(len(out), len(x))
    out[:n] = x[:n]
    return out


def render(starts, total):
    """Stereo float mix of the score, `total` seconds long."""
    if not os.path.exists(SF2):
        raise SystemExit("apt-get install fluidsynth fluid-soundfont-gm")
    s = compose(starts, total)
    band, drum = _synth(s.band, total), _synth(s.drum, total)
    pump = np.ones(len(band))                                # side-chain: the band ducks under every kick
    shape = 1 - .32 * np.exp(-np.arange(int(.22 * SR)) / SR / .07)
    for t, _, _, n, v in s.drum:
        if n == KICK and v > 70:
            i = int(t * SR)
            k = min(len(shape), len(pump) - i)
            pump[i:i + k] = np.minimum(pump[i:i + k], shape[:k])
    lv = lambda x: np.sqrt(np.mean(x ** 2)) + 1e-9
    return band / lv(band) * .115 * pump[:, None] + drum / lv(drum) * .085
