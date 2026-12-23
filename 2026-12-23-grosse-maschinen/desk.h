#pragma once
#include "kit.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <filesystem>
#include <fstream>
#include <functional>
#include <initializer_list>
#include <map>
#include <string>
#include <typeinfo>

using Stem = std::vector<float>;

// A constant or a function of the position in bars.
struct Motion {
    std::function<double(double)> f;
    Motion(double v) : f([v](double) { return v; }) {}
    Motion(int v) : Motion(double(v)) {}
    template <class F> requires std::is_invocable_r_v<double,F,double>
    Motion(F g) : f(g) {}
    double operator()(double b) const { return f(b); }
};
struct Point { double bar, value; };
// Straight lines between points, level outside them.
inline double line(double b, std::initializer_list<Point> p) {
    const Point* last = p.begin();
    for (auto& q : p) {
        if (b < q.bar) return q.bar==last->bar || b<last->bar ? last->value
                            : mix(last->value,q.value,(b-last->bar)/(q.bar-last->bar));
        last = &q;
    }
    return last->value;
}
// Sections a part plays in, as pairs of bars.
struct Span { double from, to; };
inline bool in(double b, std::initializer_list<Span> spans) {
    for (auto& s : spans) if (b>=s.from && b<s.to) return true;
    return false;
}
inline double wave(double b, double period, double phase = 0) {
    return .5+.5*std::sin(tau*(b/period+phase));
}

struct Step {
    int n, bar, i; // sixteenths since the start, bar, sixteenth within the bar
    double b;      // position in bars
    // A fixed random value for this step.
    double luck(uint32_t salt) const {
        uint32_t x = (n+7)*2654435769u^salt*374761393u;
        x = (x^(x>>15))*2246822519u;
        x = (x^(x>>13))*3266489917u;
        return ((x>>8)&65535)/65536.;
    }
    // Digits strike, dots rest. A line of 5, 7 or 13 steps drifts across the bar.
    double hit(const char* s) const {
        char c = s[n%std::strlen(s)];
        return c=='.' ? 0 : (c-'0')/9.;
    }
    // Semitones: 0-9, then a, b, c up to the octave. z, y, x fall below the root.
    double note(const char* s) const {
        char c = s[n%std::strlen(s)];
        return c>='x' ? c-'z'-1 : c>='a' ? c-'a'+10 : c>='0' && c<='9' ? c-'0' : 0;
    }
};
struct Note {
    double vel = 0, pitch = 0, len = .8, tone = .5;
    int times = 1;      // strokes sharing the step
    bool slide = false;
    double push = 0;    // sixteenths late, or early when negative
};

struct Channel {
    const char* name;
    double level = 0; // loudness against the kick while the part plays, in dB
    Motion gain = 1, pan = 0, room = 0, hall = 0, echo = 0;
    double duck = 0, low = 0, high = 0, wide = 0; // low and high are filter corners in Hz
    std::vector<Span> rest{}; // bars where the part steps out and leaves its echoes
};

// Integrated loudness with the usual weighting and gates.
inline double lufs(const Stem& L, const Stem& R) {
    struct Two { double a1,a2,b0,b1,b2,x1=0,x2=0,y1=0,y2=0;
        double run(double x) { double y=b0*x+b1*x1+b2*x2-a1*y1-a2*y2; x2=x1; x1=x; y2=y1; y1=y; return y; } };
    Two s[2] = {{-1.69065929318241,.73248077421585,1.53512485958697,-2.69169618940638,1.19839281085285},
                {-1.69065929318241,.73248077421585,1.53512485958697,-2.69169618940638,1.19839281085285}};
    Two h[2] = {{-1.99004745483398,.99007225036621,1,-2,1},{-1.99004745483398,.99007225036621,1,-2,1}};
    const int hop = rate/10;
    std::vector<double> part, block;
    double sum = 0;
    for (size_t i=0; i<L.size(); ++i) {
        double a = h[0].run(s[0].run(L[i])), b = &L==&R ? a : h[1].run(s[1].run(R[i]));
        sum += a*a+b*b;
        if (int(i%hop) == hop-1) { part.push_back(sum/hop); sum = 0; }
    }
    for (size_t i=3; i<part.size(); ++i) block.push_back((part[i]+part[i-1]+part[i-2]+part[i-3])/4);
    auto gated = [&](double gate) {
        double t = 0; int n = 0;
        for (double x : block) if (x > gate) { t += x; ++n; }
        return n ? t/n : 1e-12;
    };
    double first = gated(std::pow(10,(-70+.691)/10));
    return -.691+10*std::log10(gated(first*.1));
}

// A part steps forward for four bars each time it comes in.
inline double arrive(double b, std::initializer_list<double> entries, double boost = 2) {
    double x = 0;
    for (double e : entries) if (b >= e-.01 && b < e+4) x = boost*std::min(1.,(e+4-b)/2);
    return db(x-boost);
}

// Shoulder and limiter, with the gain that lands on the loudness target.
inline void limit(Stem& L, Stem& R, double loudness) {
    const int frames = int(L.size());
    const Stem dryL = L, dryR = R;
    const double ceiling = db(-2.2);
    const int look = rate/400;
    const double recover = 1-fall(.07);
    double gain = db(loudness-lufs(L,R));
    for (int pass=0; pass<3; ++pass) {
        std::vector<float> need(frames+look,1);
        double g = 1;
        for (int i=0; i<frames; ++i) {
            // Soft shoulder first, so the limiter only catches what remains.
            L[i] = 1.25*soft(gain*dryL[i]/1.25); R[i] = 1.25*soft(gain*dryR[i]/1.25);
            double top = std::max(std::abs(L[i]),std::abs(R[i]));
            g = std::min(top>ceiling ? ceiling/top : 1.,g+(1-g)*recover);
            need[i] = g;
        }
        std::deque<int> q; double run = 0; std::vector<float> least(frames);
        for (int i=0; i<frames+look; ++i) {
            while (!q.empty() && need[q.back()]>=need[i]) q.pop_back();
            q.push_back(i);
            if (q.front() < i-look) q.pop_front();
            if (i >= look) least[i-look] = need[q.front()];
        }
        for (int i=0; i<frames; ++i) {
            run += least[i]; if (i >= look) run -= least[i-look];
            double y = run/std::min(i+1,look);
            L[i] *= y; R[i] *= y;
        }
        double off = loudness-lufs(L,R);
        if (pass==2 || std::abs(off)<.15) break;
        gain *= db(off*1.25);
    }
}

// What a part played, for the score file. Times and lengths are in sixteenths.
struct Played { double at, len, pitch, vel, tone; };
struct Take { std::string kind; std::vector<Played> notes; };
struct Trace { std::string name; Take take; std::vector<uint8_t> level; std::vector<int> pan, echo, room, hall; int duck; };

struct Song {
    double bpm, swing;
    int bars, frames;
    double step, bar; // in samples
    Stem L, R, roomL, roomR, hallL, hallR, echoL, echoR, key;
    uint32_t seed = 1;
    bool tracing = false; // keeps what the score file needs
    std::function<void(const char*)> heard; // told about every channel once it is in the mix
    std::map<const float*,Take> takes; // by the samples they produced
    std::vector<Trace> traces;
    // Spaces shared by the channels. A score sets them to taste.
    double roomSize = .45, roomTime = .5, hallSize = 1.25, hallTime = 3.2, hallTop = 5200;
    double echoLeft = 3, echoRight = 4, echoBack = .55, echoTop = 3400, echoDuck = .4;
    double glue = .5, warmth = 0, air = 0, grit = .3;
    // The continuous mix plays a track from outside its score.
    std::function<double(const char*,double)> fader; // extra gain for a channel at a bar
    Motion lean = 0; // added to the swing

    Song(double bpm, double swing, int bars) : bpm(bpm), swing(swing), bars(bars),
        frames(int(rate*(240./bpm*bars+3))), step(rate*15/bpm), bar(rate*240/bpm) {
        for (Stem* s : {&L,&R,&roomL,&roomR,&hallL,&hallR,&echoL,&echoR,&key}) s->assign(frames,0);
    }

    // Run one instrument through the song. The score answers each step with a
    // note, and the ride turns the knobs while everything sounds.
    template <class V, class Score, class Knobs>
    Stem play(V& v, Score score, Knobs knobs, double loose = .001) {
        struct Event { int at; Hit h; };
        std::vector<Event> events;
        Noise human{seed += 2654435769u};
        for (int n=0; n<bars*16; ++n) {
            Note x = score(Step{n,n/16,n%16,n/16.});
            if (x.vel <= 0) continue;
            for (int k=0; k<x.times; ++k) {
                double at = n+x.push+double(k)/x.times;
                if (n&1) at += 2*(swing+lean(n/16.))-1;
                int when = std::max(0,int(at*step+loose*rate*human.run()));
                double vel = x.vel*(1+.05*human.run())*(k ? .72 : 1);
                events.push_back({when,{std::min(1.,vel),hz(x.pitch),x.len*step/rate/x.times,x.tone,x.slide}});
            }
        }
        std::stable_sort(events.begin(),events.end(),[](auto& a, auto& b) { return a.at<b.at; });
        Stem out(frames);
        if (tracing) {
            std::string kind = typeid(V).name();
            Take take{kind.substr(kind.find_first_not_of("0123456789")),{}};
            for (auto& [when,h] : events)
                take.notes.push_back({when/step,h.secs*rate/step,69+12*std::log2(h.f/440),h.vel,h.tone});
            takes[out.data()] = take;
        }
        size_t e = 0;
        for (int i=0; i<frames; ++i) {
            if (i%32 == 0) knobs(v,i/bar);
            while (e<events.size() && events[e].at<=i) v.hit(events[e++].h);
            out[i] = v.run();
        }
        return out;
    }
    template <class V, class Score> Stem play(V& v, Score score) {
        return play(v,score,[](V&, double) {});
    }

    // The kick also writes the curve that ducks everything else.
    template <class Score, class Knobs> Stem kick(Kick& v, Score score, Knobs knobs) {
        const int lead = rate*.004, hold = rate*.05, back = step*2.7;
        for (int n=0; n<bars*16; ++n) {
            Note x = score(Step{n,n/16,n%16,n/16.});
            if (x.vel < .6) continue;
            int at = int((n+x.push+(n&1 ? 2*(swing+lean(n/16.))-1 : 0))*step)-lead;
            for (int k=0; k<lead+hold+back; ++k) {
                if (at+k<0 || at+k>=frames) continue;
                double y = k<lead ? double(k)/lead : k<lead+hold ? 1 : .5+.5*std::cos(pi*(k-lead-hold)/back);
                key[at+k] = std::max(key[at+k],float(y));
            }
        }
        return play(v,score,knobs,0);
    }

    void put(const Stem& x, const Channel& c) {
        static const char* solo = std::getenv("MASCHINEN_SOLO");
        static const bool meters = std::getenv("MASCHINEN_METERS");
        // "64-80" saves those bars of every channel, dry and in mono.
        static const char* cut = std::getenv("MASCHINEN_STEMS");
        double first = 0, end = 0;
        std::vector<float> kept;
        if (cut) std::sscanf(cut,"%lf-%lf",&first,&end);
        Svf low, high;
        Line late(700);
        Pole split;
        // Bring the part to its level at the top of its ride.
        double top = 1e-9;
        for (int b=0; b<bars*4; ++b) top = std::max(top,c.gain(b/4.));
        const double trim = db(c.level-20-lufs(x,x))/top;
        double a=1, z=1;
        double g=0,p=0,rm=0,h=0,e=0, dg=0,dp=0,dr=0,dh=0,de=0, sum=0, bright=0, last=0;
        const bool mute = solo && !std::strstr(solo,c.name);
        Trace trace{c.name,{},{},{},{},{},{},int(std::lround(100*c.duck))};
        auto resting = [&](double b) {
            for (auto& r : c.rest) if (b>=r.from-.004 && b<r.to-.004) return true;
            return false;
        };
        if (tracing) {
            if (auto it = takes.find(x.data()); it != takes.end()) {
                trace.take.kind = it->second.kind;
                for (auto& n : it->second.notes)
                    if (!resting(n.at/16) && c.gain(n.at/16)>.003*top) trace.take.notes.push_back(n);
                takes.erase(it);
            }
            for (int b=0; b<bars; ++b)
                for (auto [curve,row] : {std::pair{&c.pan,&trace.pan},{&c.echo,&trace.echo},{&c.room,&trace.room},{&c.hall,&trace.hall}})
                    row->push_back(int(std::lround(100*(*curve)(b))));
        }
        double loud = 0; int slot = 0;
        for (int i=0; i<frames; ++i) {
            if (i%64 == 0) {
                double b = i/bar, s = i ? 1/64. : 1e9;
                auto to = [&](const Motion& r, double& now, double& d) {
                    double y = r(b);
                    if (s > 1) { now = y; d = 0; } else d = (y-now)*s;
                };
                to([&](double t) {
                    return resting(t) ? 0. : c.gain(t)*(fader ? fader(c.name,t) : 1);
                },g,dg);
                to(c.pan,p,dp);
                a = std::cos(.25*pi*(1+p))*1.4142; z = std::sin(.25*pi*(1+p))*1.4142; to(c.room,rm,dr); to(c.hall,h,dh); to(c.echo,e,de);
            }
            g+=dg; p+=dp; rm+=dr; h+=dh; e+=de;
            double y = x[i];
            if (c.low) y = low.run(y,c.low).high;
            if (c.high) y = high.run(y,c.high).low;
            y *= trim*g*(1-c.duck*key[i]);
            if (tracing) {
                loud += y*y;
                // Four levels per sixteenth, with 255 at 0 dB and 0 at -60.
                if (i+1 >= (slot+1)*step/4) {
                    double d = 10*std::log10(loud/(step/4)+1e-9);
                    trace.level.push_back(uint8_t(std::clamp((d+60)/60,0.,1.)*255));
                    loud = 0; ++slot;
                }
            }
            if (cut && i>=first*bar && i<end*bar) kept.push_back(float(y));
            if (meters) { sum += y*y; bright += (y-last)*(y-last); last = y; }
            if (mute) continue;
            double side = 0;
            if (c.wide) { side = c.wide*late.read(523); late.push(split.high(y,.03)); }
            double l = y*a+side, r = y*z-side;
            L[i]+=l; R[i]+=r;
            roomL[i]+=l*rm; roomR[i]+=r*rm;
            hallL[i]+=l*h; hallR[i]+=r*h;
            echoL[i]+=l*e; echoR[i]+=r*e;
        }
        if (tracing) traces.push_back(std::move(trace));
        if (cut) {
            std::filesystem::create_directories("build/stems");
            std::ofstream("build/stems/"+std::string(c.name)+".f32",std::ios::binary)
                .write(reinterpret_cast<const char*>(kept.data()),std::streamsize(kept.size()*sizeof(float)));
        }
        if (meters) std::fprintf(stderr,"  %-10s %6.1f dB  %6.0f Hz\n",c.name,10*std::log10(sum/frames+1e-12),
                                 rate/tau*std::sqrt(bright/(sum+1e-12)));
        if (heard) heard(c.name);
    }

    // Kick through a dark room, filtered and driven until only its shadow is left.
    Stem shadow(const Stem& kick, Motion cut, double drive = 2.5, double seconds = .9, double duck = .92) {
        Space s(.62,seconds,900,30,.02);
        Svf a, b, c;
        Stem out(frames);
        double f = 90, l, r;
        for (int i=0; i<frames; ++i) {
            if (i%64 == 0) f = cut(i/bar);
            s.run(kick[i],kick[i],l,r);
            double x = b.run(a.run(l+r,f,.8).low,f*1.15,.7).low;
            out[i] = c.run(soft(drive*x),34,.7).high*(1-duck*key[i]);
        }
        return out;
    }

    // Inserts -------------------------------------------------------------
    static void drive(Stem& x, double amount, double tilt = 0) {
        Pole p; const double a = pole(700), makeup = 1/(1+.55*(amount-1));
        for (auto& v : x) {
            double y = v+tilt*p.high(v,a);
            v = soft(amount*y+.12)*makeup-soft(.12)*makeup;
        }
    }
    static void crush(Stem& x, int hold, double levels, double wet = 1) {
        float held = 0; int k = 0;
        for (auto& v : x) {
            if (k-- <= 0) { held = std::round(v*levels)/levels; k = hold-1; }
            v = mix(v,held,wet);
        }
    }
    // kind: 0 low, 1 band, 2 high
    void sweep(Stem& x, Motion f, double q = 1, int kind = 0) {
        Svf s; double c = f(0), goal = c;
        for (int i=0; i<frames; ++i) {
            if (i%32 == 0) goal = f(i/bar);
            c += .002*(goal-c);
            s.run(x[i],c,q);
            x[i] = kind==0 ? s.low : kind==1 ? s.band : s.high;
        }
    }
    void phaser(Stem& x, double periodBars, double depth = .7, double feed = .4) {
        double z[6] = {}, fb = 0, g = 0;
        for (int i=0; i<frames; ++i) {
            if (i%16 == 0) { double f = 260*std::exp2(3.4*wave(i/bar,periodBars)); g = std::tan(pi*f/rate); g = (g-1)/(g+1); }
            double y = x[i]+feed*fb;
            for (double& s : z) { double o = g*y+s; s = y-g*o; y = o; }
            fb = y;
            x[i] = x[i]+depth*y;
        }
    }
    // Chop a held sound into steps. Each digit is a level and an underscore is a
    // gust, about five times louder than a 9.
    void chop(Stem& x, const char* steps, double shape = .75) {
        const size_t n = std::strlen(steps);
        double g = 0;
        for (int i=0; i<frames; ++i) {
            double at = i/step; int k = int(at);
            if ((k&1) && at-k < 2*(swing+lean(k/16.))-1) --k;
            char c = steps[k%n];
            double goal = c=='.' ? 0 : (c-'0')/9.;
            if (at-int(at) > shape && steps[(k+1)%n]!='_') goal *= .15;
            g += .006*(goal-g);
            x[i] *= g;
        }
    }

    void bus(); // echo, spaces, tilt and compressor
    void close(); // the last fade
    void finish(double loudness) { bus(); limit(L,R,loudness); close(); }
    void writeScore(const char* title, std::ostream& out) const;
};

inline void Song::bus() {
    // Tape echo: each side repeats at its own length and feeds the other.
    {
        Line a(size_t(step*echoLeft)+80), b(size_t(step*echoRight)+80);
        Svf la, lb, ha, hb; double clock = 0;
        for (int i=0; i<frames; ++i) {
            clock += 1/rate;
            double wow = 14*std::sin(tau*.61*clock)+5*std::sin(tau*3.7*clock)+22;
            double x = a.read(step*echoLeft+wow), y = b.read(step*echoRight+wow*.9);
            x = ha.run(la.run(x,echoTop,.7).low,190,.7).high;
            y = hb.run(lb.run(y,echoTop*.93,.7).low,210,.7).high;
            a.push(soft(echoL[i]+echoBack*(.35*x+.65*y)));
            b.push(soft(echoR[i]+echoBack*(.65*x+.35*y)));
            double g = 1-echoDuck*key[i];
            L[i] += x*g; R[i] += y*g;
            hallL[i] += .16*x; hallR[i] += .16*y;
        }
    }
    Space room(roomSize,roomTime,7200,240,.004), hall(hallSize,hallTime,hallTop,230,.024);
    for (int i=0; i<frames; ++i) {
        double l, r, a, b;
        room.run(roomL[i],roomR[i],l,r);
        hall.run(hallL[i],hallR[i],a,b);
        double g = 1-.25*key[i], h = 1-.6*key[i];
        L[i] += l*g+a*h; R[i] += r*g+b*h;
    }
    // Bus: rumble filter, tilt, slow compressor keyed above the kick, clip.
    double sum = 0;
    for (int i=0; i<frames; ++i) sum += .5*(L[i]*L[i]+R[i]*R[i]);
    double pre = db(-15)/std::sqrt(sum/frames+1e-12), env = 0, press = 1;
    Svf cutL, cutR, keyL, keyR, monoCut;
    Pole warmL, warmR, airL, airR;
    Svf inL, inR, outL, outR;
    const double up = 1-fall(.02), down = 1-fall(.16);
    for (int i=0; i<frames; ++i) {
        double l = cutL.run(L[i]*pre,27,.75).high, r = cutR.run(R[i]*pre,27,.75).high;
        // Everything below a hundred hertz sits in the center.
        double side = monoCut.run(.5*(l-r),110,.7).high, mid = .5*(l+r);
        l = mid+side; r = mid-side;
        l += warmth*warmL.low(l,pole(260))+air*airL.high(l,pole(5200));
        r += warmth*warmR.low(r,pole(260))+air*airR.high(r,pole(5200));
        // Overdriven mids return above the band that drove them.
        l += grit*outL.run(soft(7*inL.run(l,900,.6).band),1700,.6).high;
        r += grit*outR.run(soft(7*inR.run(r,900,.6).band),1700,.6).high;
        double k = keyL.run(l,150,.7).high, m = keyR.run(r,150,.7).high, p = k*k+m*m;
        env += (p-env)*(p>env ? up : down);
        if (i%16 == 0) press = db(-glue*.5*std::max(0.,10*std::log10(env+1e-9)+21));
        const double g = press;
        L[i] = l*g; R[i] = r*g;
    }
}

inline void Song::close() {
    // Fade the last room tail and close both edges on zero.
    for (int i=0; i<frames; ++i) {
        double g = std::min({1.,i/48.,(frames-1-i)/(1.5*rate)});
        L[i] *= g; R[i] *= g;
    }
}

inline void Song::writeScore(const char* title, std::ostream& out) const {
    constexpr char code[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    char text[96];
    out << "{\"title\":\"" << title << "\",\"bpm\":" << bpm << ",\"swing\":" << swing << ",\"bars\":" << bars << ",\"channels\":[";
    const char* comma = "";
    for (auto& t : traces) {
        out << comma << "\n{\"name\":\"" << t.name << "\",\"kind\":\"" << t.take.kind << "\",\"duck\":" << t.duck;
        for (auto [name,row] : {std::pair{"pan",&t.pan},{"echo",&t.echo},{"room",&t.room},{"hall",&t.hall}}) {
            out << ",\"" << name << "\":[";
            for (size_t i=0; i<row->size(); ++i) out << (i ? "," : "") << (*row)[i];
            out << ']';
        }
        out << ",\"level\":\"";
        for (size_t i=0; i<t.level.size(); i+=3) {
            size_t left = t.level.size()-i;
            uint32_t v = t.level[i]<<16 | (left>1 ? t.level[i+1]<<8 : 0) | (left>2 ? t.level[i+2] : 0);
            out << code[v>>18] << code[v>>12&63] << (left>1 ? code[v>>6&63] : '=') << (left>2 ? code[v&63] : '=');
        }
        out << "\",\"notes\":[";
        for (size_t i=0; i<t.take.notes.size(); ++i) {
            auto& n = t.take.notes[i];
            std::snprintf(text,sizeof text,"%s[%.3f,%.2f,%.2f,%.2f,%.2f]",i ? "," : "",n.at,n.len,n.pitch,n.vel,n.tone);
            out << text;
        }
        out << "]}";
        comma = ",";
    }
    out << "\n]}\n";
}
