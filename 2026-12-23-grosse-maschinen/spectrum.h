#pragma once
#include "dsp.h"
#include <algorithm>
#include <array>
#include <complex>
#include <future>
#include <stdexcept>
#include <vector>

// What the finished audio looks like, four frames per sixteenth. A frame holds
// 64 bands from 30 Hz to 16 kHz, 64 points of the middle and of the side
// signal, and the levels of left and right. Every value is one byte.
constexpr int bands = 64, points = 64, frameBytes = bands+2*points+4;

inline void fft(std::vector<std::complex<double>>& a) {
    const size_t n = a.size();
    for (size_t i=1, j=0; i<n; ++i) {
        size_t bit = n>>1;
        for (; j&bit; bit>>=1) j ^= bit;
        j ^= bit;
        if (i < j) std::swap(a[i],a[j]);
    }
    for (size_t len=2; len<=n; len<<=1) {
        const auto turn = std::polar(1.,-tau/double(len));
        for (size_t i=0; i<n; i+=len) {
            std::complex<double> w = 1;
            for (size_t k=0; k<len/2; ++k, w*=turn) {
                auto u = a[i+k], v = a[i+k+len/2]*w;
                a[i+k] = u+v; a[i+k+len/2] = u-v;
            }
        }
    }
}

#ifdef __wasm__
constexpr auto crew = std::launch::deferred; // a browser gives each program one thread
#else
constexpr auto crew = std::launch::async;
#endif

template<class Wave> std::vector<uint8_t> analyze(const Wave& L, const Wave& R, double hop) {
    constexpr int size = 4096, stride = 12; // the scope shows 16 ms
    const int total = int(L.size()/hop), length = int(L.size());
    std::vector<uint8_t> out(size_t(total)*frameBytes);
    std::array<double,bands+1> edge;
    for (int b=0; b<=bands; ++b) edge[b] = 30*std::pow(16000./30,double(b)/bands)*size/rate;
    std::vector<double> window(size);
    for (int i=0; i<size; ++i) window[i] = .5-.5*std::cos(tau*i/size);
    auto byte = [](double x) { return uint8_t(std::clamp(x,0.,1.)*255+.5); };

    auto work = [&](int from, int to) {
        std::vector<std::complex<double>> a(size);
        for (int f=from; f<to; ++f) {
            uint8_t* o = &out[size_t(f)*frameBytes];
            const int at = int(f*hop);
            for (int i=0; i<size; ++i) {
                const int k = at+i-size/2;
                a[i] = k>=0 && k<length ? .5*(L[k]+R[k])*window[i] : 0.;
            }
            fft(a);
            for (int b=0; b<bands; ++b) {
                // Low bands are narrower than a bin, so they read between bins.
                double sum = 0;
                const double lo = edge[b], hi = edge[b+1];
                if (hi-lo < 1.5) {
                    const double x = .5*(lo+hi); const int k = int(x);
                    sum = std::norm(a[k])*(1-x+k)+std::norm(a[k+1])*(x-k);
                } else {
                    for (int k=int(std::ceil(lo)); k<hi; ++k) sum = std::max(sum,std::norm(a[k]));
                }
                const double level = 10*std::log10(sum*16/(double(size)*size)+1e-12)+3*std::log2((lo+hi)/2*rate/size/1000);
                o[b] = byte((level+66)/60);
            }
            // The scope starts where the middle signal rises through zero.
            int start = std::max(1,at);
            for (int k=start; k<std::min(length,start+1600); ++k)
                if (L[k-1]+R[k-1]<=0 && L[k]+R[k]>0) { start = k; break; }
            double l = 0, r = 0;
            for (int i=0; i<points; ++i) {
                const int k = start+i*stride;
                const double x = k<length ? L[k] : 0, y = k<length ? R[k] : 0;
                o[bands+i] = byte(.5+.25*(x+y)); o[bands+points+i] = byte(.5+.5*(x-y));
            }
            for (int k=at; k<std::min(length,int(at+hop)); ++k) { l += L[k]*L[k]; r += R[k]*R[k]; }
            auto level = [&](double x) { return byte(1+10*std::log10(x/hop+1e-9)/48); };
            o[frameBytes-4] = level(l); o[frameBytes-3] = level(r);
            o[frameBytes-2] = level(.5*(l+r)); o[frameBytes-1] = 0;
        }
    };
    std::vector<std::future<void>> jobs;
    constexpr int shares = 4;
    for (int j=0; j<shares; ++j) jobs.push_back(std::async(crew,work,int(int64_t(total)*j/shares),int(int64_t(total)*(j+1)/shares)));
    for (auto& j : jobs) j.get();
    return out;
}
