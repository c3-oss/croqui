#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

constexpr double rate = 48000, pi = 3.141592653589793, tau = 2*pi;

inline double hz(double midi) { return 440*std::exp2((midi-69)/12); }
inline double db(double x) { return std::pow(10,x/20); }
inline double fall(double seconds) { return std::exp(-1/(seconds*rate)); }
inline double pole(double f) { return 1-std::exp(-tau*f/rate); }
inline double mix(double a, double b, double x) { return a+(b-a)*x; }
// Rational tanh. It reaches one at an input of three.
inline double soft(double x) {
    x = std::clamp(x,-3.,3.);
    return x*(27+x*x)/(27+9*x*x);
}

struct Noise {
    uint32_t s = 88172645;
    double run() {
        s ^= s<<13; s ^= s>>17; s ^= s<<5;
        return s/2147483648. - 1;
    }
    double unit() { return .5+.5*run(); }
};

struct Pole {
    double y = 0;
    double low(double x, double a) { return y += a*(x-y); }
    double high(double x, double a) { return x-low(x,a); }
};

// Zero-delay state-variable filter. The band output peaks at one.
struct Svf {
    double a = 0, b = 0, low = 0, band = 0, high = 0, was = -1, g = 0;
    Svf& run(double x, double f, double q = .707) {
        if (f != was) { was = f; g = std::tan(pi*std::clamp(f,15.,.45*rate)/rate); }
        const double k = 1/q;
        double v = (a+g*(x-b))/(1+g*(g+k)), w = b+g*v;
        a = 2*v-a; b = 2*w-b;
        low = w; band = k*v; high = x-k*v-w;
        return *this;
    }
};

// Four-pole ladder with a saturated input, run twice per sample.
struct Ladder {
    double s[4] = {}, was = -1, g = 0;
    double run(double x, double f, double res, double push = 1) {
        if (f != was) { was = f; g = std::tan(pi*std::clamp(f,15.,.42*rate)/(2*rate)); }
        const double G = g/(1+g), k = 4*res;
        double y = 0;
        for (int pass=0; pass<2; ++pass) {
            double S = ((s[0]*G+s[1])*G+s[2])*G+s[3];
            double u = soft((push*x*(1+.45*k)-k*S/(1+g))/(1+k*G*G*G*G));
            for (double& z : s) {
                double v = (u-z)*G;
                u = v+z;
                z = u+v;
            }
            y = u;
        }
        return y;
    }
};

// Oscillators with polynomial edge correction.
struct Osc {
    double p = 0;
    static double edge(double p, double d) {
        if (p < d) { p /= d; return p+p-p*p-1; }
        if (p > 1-d) { p = (p-1)/d; return p*p+p+p+1; }
        return 0;
    }
    double turn(double f) { p += f/rate; if (p >= 1) p -= std::floor(p); return p; }
    double sine(double f) { return std::sin(tau*turn(f)); }
    double saw(double f) { turn(f); return 2*p-1-edge(p,f/rate); }
    double pulse(double f, double w = .5) {
        turn(f);
        double d = f/rate, q = p<w ? p-w+1 : p-w;
        return (p<w ? 1 : -1)+edge(p,d)-edge(q,d);
    }
};

struct Line {
    std::vector<float> x;
    size_t at = 0;
    explicit Line(size_t n = 4) : x(n) {}
    void push(double v) { x[at] = v; if (++at == x.size()) at = 0; }
    // Value written d samples ago, between samples.
    double read(double d) const {
        int n = int(x.size()), k = int(d), i = int(at)-k-1;
        double f = d-k;
        if (i < 0) i += n;
        float a = x[i], b = x[i ? i-1 : n-1];
        return a+(b-a)*f;
    }
};

struct Allpass {
    Line line;
    double g;
    Allpass(size_t n, double gain) : line(n+2), g(gain) {}
    double run(double x) {
        double z = line.read(line.x.size()-3), y = z-g*x;
        line.push(x+g*y);
        return y;
    }
};

// Eight delay lines behind a chain of diffusers. Four of them drift.
struct Space {
    std::vector<Line> lines;
    std::vector<Allpass> left, right;
    double len[8], keep[8], sway[8] = {}, damp, floor, clock = 0;
    int wait = 0;
    Pole dull[8], thin[8];
    Line preL, preR;
    double pre;
    Space(double size, double seconds, double top, double bottom, double wait = .012)
        : damp(pole(top)), floor(pole(bottom)), preL(rate*wait+4), preR(rate*wait+4), pre(rate*wait) {
        constexpr double ms[] = {31.71,37.11,41.27,47.93,53.29,61.67,67.93,73.13};
        for (int i=0; i<8; ++i) {
            len[i] = std::floor(ms[i]*size*rate/1000);
            keep[i] = std::pow(10,-3*len[i]/(rate*seconds));
            lines.emplace_back(size_t(len[i])+24);
        }
        for (double m : {4.77,3.59,12.73,9.31}) {
            left.emplace_back(m*size*rate/1000,.66);
            right.emplace_back(m*size*rate/1000*1.071,.66);
        }
    }
    void run(double l, double r, double& outL, double& outR) {
        preL.push(l); preR.push(r);
        l = preL.read(pre-1); r = preR.read(pre-1);
        for (auto& a : left) l = a.run(l);
        for (auto& a : right) r = a.run(r);
        if (wait-- <= 0) {
            wait = 15; clock += 16/rate;
            for (int i=1; i<8; i+=2) sway[i] = 7*std::sin(clock*(2.1+.37*i)+i);
        }
        double y[8];
        for (int i=0; i<8; ++i) {
            y[i] = lines[i].read(len[i]+sway[i]);
            y[i] = thin[i].high(dull[i].low(y[i],damp),floor)*keep[i];
        }
        outL = .5*(y[0]-y[2]+y[4]-y[6]);
        outR = .5*(y[1]-y[3]+y[5]-y[7]);
        for (int h=1; h<8; h*=2)
            for (int i=0; i<8; i+=2*h)
                for (int j=i; j<i+h; ++j) {
                    double a = y[j], b = y[j+h];
                    y[j] = a+b; y[j+h] = a-b;
                }
        for (int i=0; i<8; ++i) lines[i].push(.353553*y[i]+(i&1 ? r : l)*.5);
    }
};
