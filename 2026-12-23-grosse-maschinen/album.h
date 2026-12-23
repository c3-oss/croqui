#pragma once
#include "desk.h"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <stdexcept>

void draht(Song&), knurren(Song&), ungerade(Song&), gebet(Song&);

struct Entry {
    const char* title;
    double bpm, swing;
    int bars, preview; // first bar of the excerpt
    uint32_t seed;     // fixes the noise and timing, whatever the running order
    void (*score)(Song&);
};
inline constexpr Entry tracks[] = {
    {"Draht",136,.58,192,104,2,draht},      {"Knurren",139,.57,184,124,3,knurren},
    {"Ungerade",137,.52,192,56,4,ungerade}, {"Gebet",135,.56,192,72,7,gebet},
};
inline constexpr double target = -10; // LUFS

inline std::ofstream create(const char* path) {
    std::ofstream out(path,std::ios::binary);
    out.exceptions(std::ios::badbit|std::ios::failbit);
    return out;
}

inline void save(const char* name, const Stem& L, const Stem& R, int first, int count) {
    std::ofstream out = create(name);
    auto put = [&](uint32_t x, int bytes) {
        for (int i=0; i<bytes; ++i) out.put(char(x>>(8*i)));
    };
    uint32_t bytes = count*6;
    out.write("RIFF",4); put(36+bytes,4);
    out.write("WAVEfmt ",8);
    put(16,4); put(1,2); put(2,2); put(rate,4); put(6*rate,4); put(6,2); put(24,2);
    out.write("data",4); put(bytes,4);
    Noise dither;
    const double fade = first || count<int(L.size()) ? .25*rate : 1;
    for (int i=0; i<count; ++i) {
        double g = std::min({1.,i/fade,(count-1-i)/fade});
        for (float v : {L[first+i],R[first+i]})
            put(uint32_t(std::lround(g*(8388607.*v+.5*(dither.run()+dither.run())))),3);
    }
}

inline void write(std::ostream& out, const std::vector<uint8_t>& bytes) {
    out.write(reinterpret_cast<const char*>(bytes.data()),std::streamsize(bytes.size()));
}

// The level, peak and image every render must meet.
inline void inspect(const char* title, const Stem& L, const Stem& R) {
    double peak = 0, side = 0, all = 0;
    for (size_t i=0; i<L.size(); ++i) {
        double l = L[i], r = R[i];
        if (!std::isfinite(l) || !std::isfinite(r)) throw std::runtime_error("Invalid sample");
        peak = std::max({peak,std::abs(l),std::abs(r)});
        side += (l-r)*(l-r); all += (l+r)*(l+r);
    }
    double level = lufs(L,R);
    if (peak>db(-2.1) || std::abs(level-target)>1 || side<1e-4*all)
        throw std::runtime_error("Unexpected level or stereo image");
    std::fprintf(stderr,"%-10s %6.1fs  %6.2f LUFS  peak %5.2f dBFS  side %6.1f dB\n",
                 title,L.size()/rate,level,20*std::log10(peak),10*std::log10(side/all));
}
