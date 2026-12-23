#pragma once
#include "dsp.h"

// What a sequencer hands to an instrument. Tone and strength span 0..1.
struct Hit { double vel, f, secs, tone; bool slide; };

// Drums ---------------------------------------------------------------

struct Kick {
    double tune = 48, sweep = 4.2, drop = .021, body = .13, click = .35, drive = 2.2, top = 7000;
    double t = 9, p = 0, vel = 0;
    Noise n; Pole snap, lid;
    void hit(const Hit& h) { t = 0; p = 0; vel = h.vel; }
    double run() {
        double f = tune*(1+sweep*std::exp(-t/drop)+3.1*sweep*std::exp(-t/.0035));
        p += f/rate;
        double env = std::exp(-std::max(0.,t-.045)/body)*std::min(1.,t/.0004);
        double tick = snap.high(n.run(),.35)*std::exp(-t/.0016)*click;
        t += 1/rate;
        double x = std::sin(tau*p)*env;
        // A small offset adds the even harmonics of an overdriven channel.
        double y = soft(drive*(x*(.7+.3*vel)+tick)+.18*env)-soft(.18*env);
        return lid.low(y,pole(top))*(.1+.9*vel)*(t<1.4 ? 1 : 0);
    }
};

// Six squares and noise through two bands. A closed stroke cuts an open one.
struct Hat {
    double base = 324, grit = .55, shut = .032, open = .19, band = 7600, floor = 5000;
    double env = 0, slow = 0, k = 0, vel = 0, tint = 1;
    Osc o[6]; Noise n; Svf a, b, c;
    void hit(const Hit& h) {
        vel = h.vel; env = 1; slow = 1;
        k = fall((h.tone>.5 ? open : shut)*(.75+.5*h.tone)*(.9+.2*n.unit()));
        tint = .96+.08*n.unit();
    }
    double run() {
        constexpr double r[] = {1,1.4471,1.6170,1.9265,2.5028,2.6637};
        env *= k; slow *= .9994;
        if (env < 1e-5) return 0;
        double m = 0;
        for (int i=0; i<6; ++i) m += o[i].pulse(base*r[i]*tint);
        double x = mix(m*.19,n.run()*.9,grit);
        x = .8*a.run(x,band*(.82+.25*vel),1.4).band+.5*b.run(x,12400,1.1).band;
        return soft(1.5*c.run(x,floor,.8).high*env*vel);
    }
};

struct Ride {
    double base = 418, ring = .42, bell = .5, vel = 0, env = 0, k = 0, tap = 0;
    Osc o[7]; Noise n; Svf a, b, c;
    void hit(const Hit& h) { vel = std::max(vel*env,h.vel); env = 1; tap = 1; k = fall(ring*(.6+.8*h.tone)); }
    double run() {
        constexpr double r[] = {1,1.3420,1.7327,2.1613,2.8391,3.4207,4.1953};
        env *= k; tap *= .9988;
        if (env < 1e-5) return 0;
        double m = 0;
        for (int i=0; i<7; ++i) m += o[i].pulse(base*r[i],.42);
        double wash = a.run(m*.13+n.run()*.5,6900,.9).band;
        double ping = b.run(m,5100,9).band*.24*bell;
        return soft(1.3*c.run(wash*(.55+.6*tap)+ping,3600,.8).high*env*vel);
    }
};

// Grains swing forward, then hit the wall of the shell.
struct Shaker {
    double f = 6300, q = 1.3, t = 9, vel = 0, tone = 0;
    Noise n; Svf a, b;
    void hit(const Hit& h) { t = 0; vel = h.vel; tone = h.tone; }
    double run() {
        t += 1/rate;
        if (t > .2) return 0;
        double rise = .008+.016*(1-vel), e = t<rise ? std::pow(t/rise,1.7) : std::exp(-(t-rise)/(.013+.03*tone));
        double x = a.run(n.run(),f*(.85+.3*vel),q).band;
        return 1.5*b.run(x,2600,.7).high*e*vel;
    }
};

struct Clap {
    double f = 1150, tail = .085, spread = .0105, t = 9, vel = 0;
    Noise n; Svf a, b;
    void hit(const Hit& h) { t = 0; vel = h.vel; }
    double run() {
        t += 1/rate;
        if (t > .8) return 0;
        double e = 0;
        for (int i=0; i<4; ++i) {
            double u = t-i*spread*(1+.13*i);
            if (u >= 0) e = std::max(e,std::exp(-u/(i==3 ? tail : .0042))*(i==3 ? .8 : .7+.1*i));
        }
        double x = n.run();
        x = a.run(x,f,1.5).band+.42*b.run(x,2900,.9).band;
        return soft(1.9*x*e*vel);
    }
};

struct Snare {
    double tune = 192, wires = .6, ring = .055, tail = .07, t = 9, p = 0, vel = 0;
    Noise n; Svf a, b;
    void hit(const Hit& h) { t = 0; p = 0; vel = h.vel; }
    double run() {
        t += 1/rate;
        if (t > .7) return 0;
        p += tune*(1+.9*std::exp(-t/.007))/rate;
        double skin = std::sin(tau*p)*std::exp(-t/ring)+.45*std::sin(tau*1.71*p)*std::exp(-t/(.6*ring));
        double x = n.run();
        double w = a.run(x,3300,.7).band+.5*b.run(x,7800,.8).band;
        return soft(1.7*vel*((1-wires)*1.5*skin+wires*w*std::exp(-t/(tail*(.5+.5*vel)))));
    }
};

// Tuned resonators struck by a short mallet. The mode tables give each body
// its material: frequency ratio, level, seconds.
struct Mode { double ratio, level, secs; };
struct Body {
    std::vector<Mode> modes;
    double soften = 5200, dust = .4, bend = 0, choke = .3, gain = 1;
    struct Ring { double x = 0, y = 0, c = 0, s = 0; } z[9];
    double f = 200, sag = 0, load = 0, puff = 0, tone = 1;
    int wait = 0;
    Noise n; Pole felt, felt2;
    explicit Body(std::vector<Mode> m) : modes(std::move(m)) {}
    void tuneAll() {
        for (size_t i=0; i<modes.size(); ++i) {
            double w = std::min(f*(1+sag)*modes[i].ratio,.46*rate)/rate*tau;
            double r = fall(modes[i].secs*mix(choke,1,tone));
            z[i].c = r*std::cos(w); z[i].s = r*std::sin(w);
        }
    }
    void hit(const Hit& h) {
        f = h.f; tone = h.tone; load = h.vel; puff = h.vel; sag = bend*h.vel; wait = 0;
    }
    double run() {
        if (wait-- <= 0) { tuneAll(); wait = 15; sag *= .985; }
        double a = pole(soften*(.35+.65*std::min(1.,load+puff)));
        double x = felt2.low(felt.low(load*9+puff*n.run()*dust*3,a),a);
        load *= .90; puff *= .9945;
        double y = 0;
        for (size_t i=0; i<modes.size(); ++i) {
            auto& r = z[i];
            double u = r.x*r.c-r.y*r.s+x*.013;
            r.y = r.x*r.s+r.y*r.c;
            r.x = u;
            y += r.y*modes[i].level;
        }
        return soft(gain*(y+.12*x*dust));
    }
};
namespace bodies {
    inline const std::vector<Mode> conga{{1,1,.16},{1.59,.42,.09},{2.14,.3,.07},{2.65,.22,.05},{3.6,.12,.03}};
    inline const std::vector<Mode> tom{{1,1,.24},{1.52,.3,.1},{1.98,.2,.07}};
    inline const std::vector<Mode> tamborim{{1,1,.045},{1.7,.7,.03},{2.44,.55,.024},{3.31,.35,.018}};
    inline const std::vector<Mode> wood{{1,1,.034},{2.76,.5,.018},{5.41,.28,.011}};
    inline const std::vector<Mode> agogo{{1,1,.19},{1.48,.36,.13},{2.71,.5,.11},{4.13,.24,.06},{5.32,.16,.04}};
    inline const std::vector<Mode> anvil{{1,.8,.21},{1.414,.7,.17},{2.236,.9,.13},{2.873,.6,.12},{3.606,.6,.08},{4.471,.45,.06},{5.912,.3,.04}};
    inline const std::vector<Mode> glass{{1,1,.9},{2.32,.5,.5},{4.25,.3,.26},{6.63,.16,.13}};
    inline const std::vector<Mode> pipe{{1,1,.12},{3.01,.5,.09},{5.04,.32,.06},{7.09,.18,.04}};
    inline const std::vector<Mode> clave{{1,1,.03},{1.62,.2,.012},{3.9,.22,.008}};
}

// Friction --------------------------------------------------------------

// Wet cloth pulls a stick inside a drum. The note glides from f by the tone.
struct Cuica {
    double t = 9, vel = 0, from = 500, to = 700, secs = .1;
    Osc a; Noise n; Svf skin, shell, air;
    void hit(const Hit& h) { t = 0; vel = h.vel; from = h.f; to = h.f*std::exp2((h.tone-.5)*1.7); secs = h.secs; }
    double run() {
        t += 1/rate;
        double u = t/secs;
        if (u > 1.25) return 0;
        double f = from*std::pow(to/from,std::pow(std::min(1.,u),.6))*(1+.012*n.run());
        double e = std::min(1.,t/.012)*(u<.7 ? 1 : std::max(0.,(1.25-u)/.55));
        double p = a.saw(f), grip = p*(.75+.25*n.run());
        double y = 1.1*skin.run(grip,f*1.05,2.4).band+.55*shell.run(grip,1250,3).band+.25*air.run(grip,2700,2).band;
        return soft(1.7*y*e*e*vel);
    }
};

// A dry axle: sticks and slips strike the beam, faster and then slower.
struct Creak {
    double t = 9, secs = 1, vel = 0, lo = 18, hi = 85, p = 0, load = 0, next = 1;
    Noise n; Svf m[5];
    void hit(const Hit& h) { t = 0; secs = h.secs; vel = h.vel; lo = 14+20*h.tone; hi = 60+90*h.tone; }
    double run() {
        t += 1/rate;
        double u = t/secs;
        load *= .93;
        if (u < 1) {
            p += (lo+(hi-lo)*std::sin(pi*std::pow(u,.7)))/rate;
            if (p >= next) { p = 0; next = .7+.6*n.unit(); load = vel*(.5+.5*n.unit())*std::sin(pi*u); }
        }
        constexpr double f[] = {187,418,866,1490,2710}, g[] = {.9,1,.9,.6,.3};
        double y = 0, x = load*(1+.5*n.run());
        for (int i=0; i<5; ++i) y += g[i]*m[i].run(x,f[i]*(1+.03*std::sin(7*t)),13).band;
        return soft(3*y);
    }
};

// Steel wire on a gourd. A low tone leaves the wire buzzing against a stone.
struct Wire {
    Line line{2400};
    double f = 140, aim = 140, load = 0, buzz = 0, want = 0, hold = .9975, mouth = 700, shine = .5;
    Noise n; Pole loss, bow; Svf gourd, hum;
    void hit(const Hit& h) {
        aim = h.f; load = h.vel; want = 1-h.tone;
        hold = h.tone>.5 ? .9982 : .982;
    }
    double run() {
        f += .004*(aim-f);
        buzz += .01*(want-buzz);
        load *= .991;
        double d = rate/f, y = line.read(d-1.9);
        y = loss.low(y,.42+.4*shine)*hold;
        // The stone clips one side of the swing and rattles.
        double limit = mix(2,.06,buzz);
        if (y > limit) y = limit+(y-limit)*.35+buzz*.12*n.run()*std::abs(y);
        double pick = bow.low(n.run(),.45)*load*load*3.5;
        line.push(soft(y+pick));
        double open = gourd.run(y,mouth,2.6).band, low = hum.run(y,230,1.4).band;
        return soft(3.4*(.7*open+.5*low+.45*y));
    }
};

// Four short steel strings on a small box, brushed down and up. A low tone
// leaves the hand on the strings.
struct Strum {
    std::vector<double> notes{0,7,12,12.06};
    double spread = .0055, bright = .6, ring = .9, mute = .045;
    struct String { Line line{1200}; Pole loss; double f = 200, keep = 0, load = 0; int wait = -1; } s[4];
    double vel = 0; bool up = false;
    Noise n; Pole nail; Svf box, top;
    void hit(const Hit& h) {
        vel = h.vel;
        double secs = mute*std::pow(ring/mute,h.tone);
        for (int i=0; i<4; ++i) {
            s[i].f = h.f*std::exp2(notes[i]/12);
            s[i].keep = std::exp(-6.9/(s[i].f*secs));
            s[i].wait = int((up ? 3-i : i)*spread*(1.3-.6*vel)*rate);
        }
        up = !up;
    }
    double run() {
        double x = nail.low(n.run(),.08+.3*bright), y = 0;
        for (auto& w : s) {
            if (w.wait >= 0 && w.wait-- == 0) w.load = vel;
            w.load *= .984;
            double z = w.loss.low(w.line.read(rate/w.f-1.8),.36+.4*bright)*w.keep;
            w.line.push(z+x*w.load);
            y += z+.25*x*w.load;
        }
        return soft(1.6*(.7*y+1.1*box.run(y,330,1.1).band+.22*top.run(y,2300,1.2).band));
    }
};

// Voice ------------------------------------------------------------------

// Tone moves through five vowels: u o a e i. A hit slides toward the next one.
struct Throat {
    double breath = .12, vowel = .5, turn = .25, grit = 1.6, t = 9, vel = 0, f = 90, aim = 90, secs = .2;
    Osc a, b; Noise n; Svf m[4]; Pole tilt;
    void hit(const Hit& h) { if (!h.slide) t = 0; vel = h.vel; aim = h.f; if (!h.slide) f = h.f*1.09; vowel = h.tone; secs = h.secs; }
    double run() {
        constexpr double F[5][4] = {{310,820,2250,3200},{520,880,2420,3250},{740,1230,2580,3400},{500,1780,2500,3500},{290,2230,2950,3650}};
        t += 1/rate;
        if (t > secs+.12) return 0;
        f += .0011*(aim-f);
        double u = std::clamp(vowel+turn*std::sin(pi*std::min(1.,t/secs)),0.,1.)*3.999;
        int k = int(u); u -= k;
        double wob = 1+.006*std::sin(tau*5.1*t);
        double cords = tilt.low(a.saw(f*wob)*.8+.35*b.pulse(f*.5,.3),.5);
        double x = cords+breath*n.run()*(1+3*std::exp(-t/.018));
        constexpr double g[] = {1,.75,.42,.3}, q[] = {7,9,11,12};
        double y = 0;
        for (int i=0; i<4; ++i) y += g[i]*m[i].run(x,mix(F[k][i],F[k+1][i],u),q[i]).band;
        double e = std::min(1.,t/.007)*(t<secs ? 1 : std::exp(-(t-secs)/.03));
        return soft(grit*2.2*y*e*vel)*.8;
    }
};

// Low end ----------------------------------------------------------------

struct Sub {
    double body = 0, snap = 0; // an octave above, and a pitch drop on the attack
    double fold = .6, attack = .004, release = .03, shape = 0, f = 45, aim = 45, vel = 0, env = 0, t = 9, secs = .1;
    Osc a; Pole lid;
    double top = 900;
    void hit(const Hit& h) { aim = h.f; if (!h.slide) { f = h.f; t = 0; } else t = std::min(t,attack); vel = h.vel; secs = h.secs; }
    double run() {
        t += 1/rate;
        f += .0025*(aim-f);
        double goal = t<secs ? vel*std::exp(-t*shape) : 0;
        env += (goal-env)*(1-std::exp(-1/(rate*(goal>env ? attack : release))));
        double x = a.sine(f*(1+snap*std::exp(-t/.012)))*env;
        x += body*std::sin(2*tau*a.p+.7)*env;
        return lid.low(soft((1+4*fold)*x)/(1+.9*fold),pole(top));
    }
};

// Two operators with feedback. The index falls within each note.
struct Fm {
    double ratio = 1, index = 3, drop = .07, decay = .2, feed = .3, floor = .15, drive = 1.2;
    double t = 9, f = 90, aim = 90, vel = 0, last = 0, secs = .1, tone = .5;
    Osc c, m;
    void hit(const Hit& h) { aim = h.f; if (!h.slide) { t = 0; f = h.f; } vel = h.vel; tone = h.tone; secs = h.secs; }
    double run() {
        t += 1/rate;
        f += .003*(aim-f);
        double gate = t<secs ? 1 : std::exp(-(t-secs)/.012);
        double e = std::exp(-t/decay)*std::min(1.,t/.0012)*gate;
        if (e < 1e-5) return 0;
        double i = index*(.35+1.3*tone)*(floor+(1-floor)*std::exp(-t/drop))*(.5+.5*vel);
        m.turn(f*ratio);
        last = std::sin(tau*m.p+feed*last);
        return soft(drive*std::sin(tau*c.turn(f)+i*last)*e*vel);
    }
};

// One oscillator into a ladder with accents and slides.
struct Mono {
    double cut = 300, res = .7, env = 3, decay = .16, wave = 0, push = 1.4, sub = 0, accent = .6;
    double f = 60, aim = 60, vel = 0, t = 9, secs = .1, amp = 0, bite = 0;
    Osc a, b; Ladder lad; Pole dc;
    void hit(const Hit& h) {
        aim = h.f; vel = h.vel; secs = h.secs;
        if (!h.slide) { t = 0; f = h.f; }
        bite = std::max(bite,accent*std::max(0.,h.vel-.7)/.3);
    }
    double run() {
        t += 1/rate;
        f += .0016*(aim-f);
        bite *= .99985;
        double goal = t<secs ? .6+.4*vel : 0;
        amp += (goal-amp)*(goal>amp ? .02 : .003);
        double x = mix(a.saw(f),(a.p<.5 ? 1 : -1)+Osc::edge(a.p,f/rate)-Osc::edge(a.p<.5 ? a.p+.5 : a.p-.5,f/rate),wave)+sub*b.pulse(f*.5);
        double c = cut*std::exp2(env*(.45+.55*vel)*std::exp(-t/(decay*(1-.45*bite)))+1.3*bite);
        double y = lad.run(.6*x,c,std::min(1.04,res+.12*bite),push);
        return dc.high(y,.0008)*amp*(1+.5*bite);
    }
};

// Pitched voices ------------------------------------------------------------

// Folded sine into a gate that closes its filter and its level together.
struct Gate {
    double fold = 1.6, decay = .12, shade = .6, t = 9, vel = 0, f = 200, env = 0, k = .1;
    Osc a; Svf low;
    void hit(const Hit& h) { vel = h.vel; f = h.f; env = 1; k = decay*(.4+1.2*h.tone); }
    double run() {
        // The light-dependent resistor opens fast and trails off slowly.
        env -= env*(1/(k*rate))*(.35+1.3*env);
        if (env < 2e-4) return 0;
        double x = std::sin(fold*(.4+.6*vel)*(.6+.4*env)*pi*(a.sine(f)+shade*.25));
        return low.run(x,70+9000*env*env*vel,.8).low*std::sqrt(env)*vel;
    }
};

// Two detuned saws, a width-modulated pulse and a smooth two-pole filter.
struct Pair {
    double cut = 500, q = 2, env = 1.5, attack = .004, decay = .25, hold = .3, drift = .006, width = .5, noise = 0;
    double t = 9, f = 110, aim = 110, vel = 0, amp = 0, secs = .2, clock = 0;
    Osc a, b, c; Svf low, low2; Noise n;
    void hit(const Hit& h) { aim = h.f; vel = h.vel; secs = h.secs; if (!h.slide) { t = 0; f = h.f; } }
    double run() {
        t += 1/rate; clock += 1/rate;
        f += .002*(aim-f);
        double e = t<secs ? hold+(1-hold)*std::exp(-t/decay) : 0;
        amp += (e*vel-amp)*(1-std::exp(-1/(rate*(e*vel>amp ? attack : .035))));
        double w = width+.3*std::sin(tau*.23*clock);
        double x = .5*a.saw(f*(1+drift))+.5*b.saw(f*(1-drift))+.4*c.pulse(f*.5,w)+noise*n.run();
        double cc = cut*std::exp2(env*std::exp(-t/decay)*vel);
        return soft(low2.run(low.run(x,cc,q).low,1.7*cc,.7).low*1.2)*amp;
    }
};

// Up to five notes of two saws through one band. The chord is set by its intervals.
struct Stab {
    std::vector<double> notes{0,3,7,10};
    double cut = 700, q = 1.6, env = 2, decay = .12, amp = .18, drift = .004, floor = 180;
    double t = 9, f = 110, vel = 0;
    Osc o[10]; Ladder lad; Svf thin;
    void hit(const Hit& h) { t = 0; f = h.f; vel = h.vel; }
    double run() {
        t += 1/rate;
        double e = std::exp(-t/amp)*std::min(1.,t/.002);
        if (e < 1e-5) return 0;
        double x = 0;
        for (size_t i=0; i<notes.size(); ++i) {
            double g = f*std::exp2(notes[i]/12);
            x += o[2*i].saw(g*(1+drift*(1+.2*i)))+o[2*i+1].pulse(g*(1-drift),.4);
        }
        double y = lad.run(x/notes.size(),cut*std::exp2(env*std::exp(-t/decay)*vel),.18*q,1.5);
        return 1.5*thin.run(y,floor,.7).high*e*vel;
    }
};

// Drawbars with a hard key contact.
struct Organ {
    std::vector<double> notes{0,7,10};
    double decay = .16, drive = 1.8, t = 9, f = 110, vel = 0, secs = .1;
    Osc o[15]; Noise n; Pole lid;
    void hit(const Hit& h) { t = 0; f = h.f; vel = h.vel; secs = h.secs; }
    double run() {
        constexpr double bar[] = {.5,1,1.498,2,3}, g[] = {.7,1,.45,.5,.25};
        t += 1/rate;
        double e = std::exp(-t/decay)*(t<secs ? 1 : std::exp(-(t-secs)/.008));
        if (e < 1e-5) return 0;
        double x = 0;
        for (size_t k=0; k<notes.size(); ++k)
            for (int i=0; i<5; ++i) x += g[i]*(1+(i>2)*std::exp(-t/.03))*o[5*k+i].sine(f*bar[i]*std::exp2(notes[k]/12));
        x += .8*n.run()*std::exp(-t/.0014);
        return lid.low(soft(drive*x/notes.size()*e*vel),.55);
    }
};

// Hammered string for short dark keys.
struct Key {
    double hold = .994, bright = .5, load = 0, f = 110, f2 = 110;
    Line a{2400}, b{2400}; Noise n; Pole la, lb, felt;
    void hit(const Hit& h) { load = h.vel; f = h.f; f2 = h.f*1.0021; hold = .985+.013*h.tone; }
    double run() {
        load *= .985;
        double x = felt.low(n.run(),.2+.5*bright)*load;
        double y = la.low(a.read(rate/f-1.6),.45+.4*bright)*hold, z = lb.low(b.read(rate/f2-1.6),.45+.4*bright)*hold;
        a.push(x+y); b.push(x+z);
        return soft(4*(y+z)+.6*x);
    }
};

// Continuous beds -----------------------------------------------------------

// Detuned saws that never stop, through a filter the score holds.
struct Drone {
    std::vector<double> notes{0,.07,12.05,19};
    double root = 55, cut = 300, q = 1.2, ring = 0, level = 1;
    Osc o[8], r; Ladder lad; Svf notch;
    double clock = 0;
    void hit(const Hit&) {}
    double run() {
        clock += 1/rate;
        double x = 0;
        for (size_t i=0; i<notes.size(); ++i)
            x += o[i].saw(root*std::exp2(notes[i]/12)*(1+.0015*std::sin(tau*(.05+.021*i)*clock+i)));
        x /= notes.size();
        x = mix(x,x*r.sine(root*2.757)*1.8,ring);
        double y = lad.run(x,cut,.2*q,1.3);
        notch.run(y,700+500*std::sin(tau*.043*clock),.8);
        return level*(notch.low+notch.high)*1.4;
    }
};

// Hiss, crackle and a slow band of wind.
struct Air {
    double hiss = .3, dust = .4, wind = .5, f = 900, level = 1, pop = 0;
    Noise n; Svf a, b, c;
    void hit(const Hit&) {}
    double run() {
        double x = n.run();
        if (n.unit() < 9/rate*dust) pop = (.3+.7*n.unit())*(n.run()>0 ? 1 : -1);
        pop *= .86;
        return level*(hiss*.12*b.run(x,5200,.6).high+wind*.5*a.run(x,f,3.5).band+.6*c.run(pop,2600,1.2).band);
    }
};
