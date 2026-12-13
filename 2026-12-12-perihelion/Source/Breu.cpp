#include "Sound.hpp"

constexpr int bpm = 144, beat = sr * 60 / bpm, step = beat / 4, bar = beat * 4;
constexpr float root = 19.f * sr / beat;
static_assert(72 * bar == length);

vector<float> kicks(length), sub(length), pump(length, 1.f);
vector<Stereo> kit(length), hook(length), room(length), dub(length);
array<unsigned char, 72 * 16> accents;

struct Filter {
    float lo = 0, bp = 0;
    float band(float x, float hz, float loss) {
        const float g = 2 * sinf(.5f * tau * hz * dt);
        lo += g * bp;
        bp += g * (x - lo - loss * bp);
        return bp;
    }
};
void hit(int n, Stereo signal, float space, float send = 0) {
    n = wrap(n);
    kit[n] += signal;
    room[n] += signal * space;
    dub[n] += signal * send;
}

void kick(int tick, float gain) {
    accents[tick] = lroundf(255 * gain);
    int onset = tick * step;
    Filter click;
    for (int i = -300; i < beat; i++) {
        int j = wrap(onset + i);
        float t = i * dt;
        pump[j] = min(pump[j], 1 - gain * .96f * ramp((i + 300) / 300.f) * (1 - ramp((t - .047f) / .137f)));
        if (i < 0) continue;
        float phase = root * t + 2.32f * (1 - envExp(t, 43)) + .95f * (1 - envExp(t, 185)) +
                      .39f * (1 - envExp(t, 680));
        float body = osc(phase) + .12f * osc(phase * 2 + .09f) * envExp(t, 14);
        float snap = .45f * click.band(randomUnit(), 2950, .58f) * envExp(t, 385);
        float knock = .32f * osc(166 * t + .54f * (1 - envExp(t, 112))) * envExp(t, 62);
        float tone = tanhf((1.57f + 1.16f * envExp(t, 21)) * body + knock);
        float s = (tone + snap) * ramp(i / 10.f) * envExp(t, 4.1f) * ramp((.25f - t) / .153f) * gain;
        kicks[j] += .68f * s;
        room[j] += Stereo{s, s} * .13f;
    }
}

// Nineteen cycles per beat keep the overlapping low tails phase coherent.
void low(int tick, float level, float bite) {
    const int start = tick * step;
    for (int i = 0; i < step * 3; i++) {
        float t = i * dt, p = root * t + (tick % 4) * .75f;
        float env = ramp(i / 234.f) * envExp(t, 10.2f) * ramp((.31f - t) * 11);
        float a = envExp(t, 27) * bite;
        float w = osc(p + .085f * a) + .32f * osc(2 * p + .03f) + .24f * osc(3 * p + .11f) * a +
                  .23f * osc(4 * p) * a;
        sub[wrap(start + i)] += tanhf(1.38f * w) * level * env;
    }
}

void skin(int start, float freq, float gain, float panPos, float tight, float slap) {
    Stereo dir = pan(panPos * 1.37f);
    Filter air;
    for (int i = 0; i < sr * .36f / tight; i++) {
        float t = i * dt, u = t * tight;
        float phi = freq * t + .56f * (1 - envExp(u, 64)) + .19f * (1 - envExp(u, 260));
        float shell =
            osc(phi + .09f * osc(phi * 1.43f) * envExp(u, 38)) + .38f * osc(phi * 1.57f) * envExp(u, 17);
        float edge = .30f * osc(phi * 2.47f) + .67f * air.band(randomUnit(), 1760, .65f);
        float s = shell * envExp(u, 21) + edge * envExp(u, 145) * slap;
        hit(start + i, dir * (gain * tanhf(1.62f * s) * ramp(i / 25.f)), .29f, .12f * slap);
    }
}

void snare(int start, float gain, float p) {
    Stereo dir = pan(p);
    Filter skin, body;
    for (int i = 0; i < sr * .23f; i++) {
        float t = i * dt, n = randomUnit();
        float rasp = skin.band(n, 1950, .98f) + .41f * body.band(n, 940, .61f);
        float env = envExp(t, 31) + .68f * envExp(fmodf(t, .0095f), 215) * envExp(t, 52);
        float tone = osc(186 * t + .38f * (1 - envExp(t, 88))) * envExp(t, 42);
        hit(start + i, dir * (gain * ramp(i / 20.f) * tanhf(.84f * tone + 1.58f * rasp * env)), .52f, .06f);
    }
}

enum class Metal { Tick, Air, Open, Ride };
void brass(int start, float gain, float p, Metal kind) {
    float hi = 0, lo = 0, prev = 0;
    bool ride = kind == Metal::Ride, soft = kind == Metal::Air;
    float rate = ride ? 6.6f : soft ? 34 : kind == Metal::Open ? 15 : 72;
    float skew = 1 + .019f * randomUnit();
    Stereo dir = pan(p);
    for (int i = 0; i < sr * 6.5f / rate; i++) {
        float t = i * dt, v = t * skew;
        float n = randomUnit();
        float alloy = osc(5279 * v + .41f * osc(3137 * v)) + .61f * osc(7321 * v + .33f * osc(5527 * v));
        if (ride) alloy += .76f * osc(3286 * v + .24f * osc(1837 * v));
        float w = n + alloy * (ride ? .39f : soft ? .042f : .17f);
        hi += .56f * (w - hi);
        lo += .27f * (hi - lo);
        float x = (w - hi) * .83f + (hi - lo) * .39f;
        float ticky = (x + prev * .65f) * envExp(t, rate);
        prev = x;
        float env = ramp(t * (soft ? 113 : ride ? 370 : 4200));
        if (!ride) env *= ramp((.114f - t) * 46);
        auto s = dir * (gain * ticky * env);
        hit(start + i, s, ride ? .36f : .18f);
    }
}

void throat(int start, float f, float strength, float colour, float p, float lengthScale, float send) {
    Filter chest, nose, buzz;
    Stereo dir = pan(p);
    for (int i = 0; i < sr * .39f * lengthScale; i++) {
        float t = i * dt, u = t / lengthScale;
        float sweep = envExp(u, 17), bite = colour * sweep;
        float phi = t * f + .12f * (1 - envExp(u, 77));
        float pm = (.095f + .34f * bite) * osc(1.494f * phi + .12f * osc(phi * 3.006f));
        float reed = osc(phi + pm) + .41f * osc(2.007f * phi + pm) + .18f * randomUnit() * sweep;
        float wave = tanhf(2.12f * reed);
        float vowel = chest.band(wave, 321 + 395 * bite, .27f);
        vowel += .63f * nose.band(wave, 836 + 879 * colour - 530 * bite, .23f);
        vowel += .35f * buzz.band(wave, 2410 - 468 * bite, .29f);
        float env = ramp(u * 460) * (.65f * envExp(u, 24) + .35f * envExp(u, 11)) * ramp((.39f - u) * 13);
        float s = tanhf(vowel * .9f + .29f * wave) * strength * env;
        int j = wrap(start + i);
        hook[j] += dir * s;
        dub[j] += dir * (s * send);
        room[j] += dir * (s * .41f);
    }
}

void scrape(int end, float bars, float level) {
    int n = bars * bar;
    Filter a, b;
    for (int i = 0; i < n; i++) {
        float t = i * dt, x = float(i) / n, v = x * x * x;
        float nse = randomUnit();
        float r = a.band(nse, 163 + 463 * v, .083f) + b.band(nse, 656 + 2100 * v, .17f) * .55f;
        float rasp = osc(root * t * 3 + .09f * osc(17.31f * t)) + .54f * osc(2.994f * root * t);
        float env = ramp(x) * ramp((n - i) * dt * 14);
        auto s =
            pan(.59f * osc(t * .62f)) * (level * (.56f * r + rasp) * env * (.71f + .29f * osc(t * 7.2f)));
        int j = wrap(end - n + i);
        hook[j] += s;
        room[j] += s * 1.15f;
    }
}

void chamber(int start, float level, float position, float pitch) {
    Filter a, b, c;
    float detune = 1 + .008f * randomUnit();
    for (int i = 0; i < beat * 3; ++i) {
        float t = i * dt;
        float breath = envExp(t, 8.3f) * ramp(t * 66);
        float f = pitch * detune;
        float e = randomUnit() * .41f + .62f * osc(f * t + .37f * osc(1.41f * f * t));
        float s = a.band(e, f * 2.68f, .043f) + b.band(e, f * 4.46f, .062f) * .52f;
        s += .31f * c.band(e, f * 7.63f, .072f);
        float amp = tanhf(s * .94f) * breath * level;
        Stereo ring = pan(position) * amp;
        int j = wrap(start + i);
        hook[j] += ring;
        room[j] += ring * .93f;
        dub[j] += ring * .47f;
    }
}

void score() {
    // Accents on a swung 16th grid, with a second voice cycling over five steps.
    constexpr float swing[] = {0, .104f, -.014f, .085f};
    constexpr float bass[] = {0, .41f, .27f, .78f, 0, .6f,  .86f, .29f,
                              0, .47f, .18f, .88f, 0, .55f, .72f, .53f};
    constexpr float shaker[] = {.18f, .76f, .36f, .45f, .2f,  .51f, .16f, .93f,
                                .15f, .38f, .59f, .84f, .12f, .93f, .35f, .52f};
    constexpr float voice[] = {0, 0, 1, 0, 0, .57f, 0, 0, .37f, 0, 0, .95f, 0, 0, .59f, 0};
    constexpr float tom[] = {0, .51f, 0, 1, 0, 0, .69f, 0, 0, .87f, 0, 0, 0, .31f, 0, .68f};
    for (int b = 0; b < 72; b++) {
        bool hollow = b >= 36 && b < 40;
        bool peak = (b >= 24 && b < 36) || (b >= 48 && b < 64);
        bool open = (b >= 8 && b < 32) || (b >= 40 && b < 68);
        bool heat = (b >= 28 && b < 35) || (b >= 56 && b < 63);
        bool ghosts = (b % 8 == 7 || b == 35 || b == 39);
        if (b == 8 || b == 16 || b == 24 || b == 36 || b == 40 || b == 48 || b == 56 || b == 64)
            scrape(b * bar, b == 40 ? 3.f : 1.5f, b == 40 ? .112f : .064f);
        for (int k = 0; k < 16; k++) {
            int tick = b * 16 + k, grid = tick * step;
            int s = grid + int(step * swing[k % 4] + randomUnit() * 68);
            float q = tick / 16.f;
            bool space = (b == 15 && k >= 12) || (b == 35 && k >= 10) || (b == 39 && k >= 12) ||
                         (b == 55 && k >= 12) || (b == 63 && k >= 8);
            if (space) continue;
            if (k == 7 || (b % 2 == 1 && k == 13) || (hollow && k == 3)) {
                bool latched = b >= 40 && b < 64;
                float level = hollow ? .245f : latched ? .148f : b < 16 ? .091f : .139f;
                float f = root * (latched && k == 7 ? 3.f : 4.f);
                chamber(s + 120, level, k == 7 ? -.69f : .73f, f);
            }
            if (!hollow && k % 4 == 0) kick(tick, 1);
            if (hollow && b == 36 && k == 0) kick(tick, .71f);
            if ((b == 7 || b == 23 || b == 47 || b == 71) && k == 14) kick(tick, .49f);
            if (!hollow && k % 4 != 0) {
                int index = b % 4 == 3 ? (k + 8) % 16 : k;
                float amount = b < 4 ? .25f : b >= 68 ? .27f : .395f;
                low(tick, amount * bass[index], .83f + .22f * osc(q * .27f));
            }
            if (b >= 2 && b < 71 && (!hollow || b >= 38)) {
                float a = shaker[k] * (.88f + .15f * randomUnit());
                brass(s - 98, .28f * a, k % 4 == 1 ? -.61f : .43f, Metal::Air);
                if (k % 4 != 2 && (peak || k % 2 == 1))
                    brass(s + 122, .12f * (1.24f - a), k % 4 == 3 ? .47f : -.23f, Metal::Tick);
            }
            if (k % 4 == 2 && !hollow) {
                bool longer = open && (k != 10 || b % 2);
                brass(grid - 96 + int(randomUnit() * 49), (longer ? .38f : .28f) * (k == 6 ? .81f : 1.f),
                      -.22f, longer ? Metal::Open : Metal::Tick);
            }
            if (heat && k % 4 == 0) brass(s + 184, .166f, .38f, Metal::Ride);
            if (!hollow && k % 8 == 4 && b >= 4 && b < 68) snare(grid + 134, peak ? .4f : .324f, -.07f);
            if ((b % 4 == 3 || b == 39) && k == 11) snare(s, .125f, .32f);
            if (ghosts && k >= 8 && k % 3 == 2) skin(s, 206, .16f, .26f, 1.76f, 1.1f);
            if (!hollow || b >= 38) {
                float a = tom[(k + ((b % 4 == 2) ? 4 : 0)) % 16];
                if (a > 0) {
                    bool high = k == 6 || k == 9 || k == 13;
                    float f = root * (high ? 3.99f : 2.5f) * (1 + randomUnit() * .011f);
                    skin(s - 98, f, (peak ? .32f : .257f) * a, high ? .24f : -.21f, high ? 1.41f : 1.13f,
                         .92f);
                }
                if (b >= 8 && b < 64 && (tick % 5 == 1 || tick % 5 == 4)) {
                    float vol = tick % 5 == 1 ? .142f : .068f;
                    skin(s + 145, 377 + 21 * osc(q * .076f), vol, .47f * osc(q * .18f), 3.1f, 1.81f);
                }
            }
            int rotation = (b >= 24 && b < 36) ? 3 : (b >= 48 && b < 56) ? 6 : 0;
            float a = voice[(k + rotation) % 16];
            if (b % 4 == 3 && k == 15) a = .54f;
            if (hollow) a = (k == 2 || k == 8 || k == 11) ? .71f : 0;
            if (a > 0 && (b >= 4 || k == 2 || k == 11) && b < 70) {
                float colour = .55f + .23f * osc(q / 8 - .2f) + .16f * osc(q * .48f) + .22f * heat;
                float size = (hollow ? 1.94f : peak ? .87f : 1.07f) * (a > .8f ? 1.f : .65f);
                float f = root * ((k == 14 || k == 5) ? 2.994f : 2.f);
                float level = b < 8 ? .19f : b < 16 ? .24f : b >= 64 ? .17f : .329f;
                throat(s + 68, f, a * level, colour, .49f * osc(tick / 48.f), size,
                       (ghosts || hollow) ? .97f : .26f);
            }
            if ((b >= 16 && b < 36) || (b >= 40 && b < 64)) {
                if ((tick + 1) % 3 == 0 && k % 4 != 0) {
                    float edge = .5f + .5f * osc(q / 4 + .32f);
                    throat(s - 114, root * 4.23f, .085f + .065f * edge, .72f + .28f * edge, .48f, .32f, .58f);
                }
            }
        }
    }
}

void mix() {
    constexpr int delayTimes[] = {797, 1013, 1451, 1747, 2017, 2381, 2711, 3163};
    vector<vector<float>> lines;
    for (int n : delayTimes)
        lines.emplace_back(n);
    float damp[8] = {}, dc[8] = {};
    vector<float> left(3 * step), right(5 * step);
    Stereo lop, hip, filter, air, bottomBand, topBand;
    for (int i = 0; i < length * 2; i++) {
        int j = i % length;
        Stereo delayed = {left[i % left.size()], right[i % right.size()]};
        lop = lop * .68f + delayed * .32f;
        hip = hip * .963f + lop * .037f;
        Stereo echo = lop + hip * (-1);
        left[i % left.size()] = dub[j].r + .53f * echo.r;
        right[i % right.size()] = dub[j].l + .56f * echo.l;
        Stereo input = room[j] + echo * .49f;
        float sum = 0;
        for (int k = 0; k < 8; k++) {
            float val = lines[k][i % delayTimes[k]];
            damp[k] += .43f * (val - damp[k]);
            dc[k] += .023f * (damp[k] - dc[k]);
            sum += damp[k] - dc[k];
        }
        for (int k = 0; k < 8; k++) {
            float side = k % 2 ? input.r : input.l;
            lines[k][i % delayTimes[k]] = (k & 2 ? side : -side) + (damp[k] - dc[k] - .25f * sum) * .77f;
        }
        Stereo hall = {damp[0] - damp[3] + damp[5] - damp[6], damp[1] - damp[2] + damp[4] - damp[7]};
        Stereo percussion = kit[j];
        percussion = {tanhf(percussion.l * 1.63f) * .71f, tanhf(percussion.r * 1.63f) * .71f};
        float bottom = kicks[j] + tanhf(sub[j] * 1.28f) * pump[j] * .82f;
        Stereo bed = hook[j] + hall * .256f + echo * .82f;
        Stereo raw =
            Stereo{bottom, bottom} + percussion * (.88f + .12f * pump[j]) + bed * (.70f + .30f * pump[j]);
        bottomBand = bottomBand * .937f + raw * .063f;
        topBand = topBand * .585f + raw * .415f;
        raw += (topBand + bottomBand * (-1)) * .83f;
        air = air * .28f + raw * .72f;
        raw = air;
        filter = filter * .9976f + raw * .0024f;
        Stereo out = raw + filter * (-1);
        if (i >= length) kit[j] = {.846f * tanhf(out.l * 1.52f), .846f * tanhf(out.r * 1.52f)};
    }
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    score();
    mix();
    FILE *grid = fopen(argv[1], "wb");
    if (!grid || fwrite(accents.data(), 1, accents.size(), grid) != accents.size() || fclose(grid)) return 1;
    return fwrite(kit.data(), sizeof(Stereo), length, stdout) == length ? 0 : 1;
}
