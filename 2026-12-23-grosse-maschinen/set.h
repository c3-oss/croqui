#pragma once
#include "album.h"

// One set without a stop. The scores render at a single tempo, so tracks that
// overlap stay locked to the sample.
namespace set {
constexpr double bpm = 137;
constexpr double bar = rate*240/bpm;
constexpr const char* title = "Große Maschinen (Nonstop)";

// Each track starts under the end of the one before. The kick changes hands
// when the old bass leaves, and the new bass arrives as the old track ends.
constexpr int handover = 4; // bars into the new track
struct Join { int track, overlap; };
constexpr Join joins[] = {{0,0},{1,16},{2,16},{3,12}};

struct Cue { int track, at, in, out; }; // bars: start in the set, kick span in the track
inline std::vector<Cue> plan() {
    std::vector<Cue> cues;
    int end = 0;
    for (auto& j : joins) {
        int at = end-j.overlap;
        if (!cues.empty()) cues.back().out = at+handover-cues.back().at;
        cues.push_back({j.track,at,cues.empty() ? 0 : handover,tracks[j.track].bars});
        end = at+tracks[j.track].bars;
    }
    return cues;
}
inline bool kick(const char* name) { return !std::strcmp(name,"kick") || !std::strcmp(name,"shadow"); }

struct Render { Stem L, R; };
using Heard = std::function<void(const char*)>;
inline Render perform(const Cue& c, double before, Heard heard = {}) {
    const Entry& e = tracks[c.track];
    Song s(bpm,e.swing,e.bars);
    s.seed = e.seed*374761393u;
    s.heard = heard;
    s.fader = [&](const char* name, double b) {
        // Closes in the gap before a bar line, ahead of the first stroke.
        return kick(name) && (b < c.in-.006 || b >= c.out-.006) ? 0. : 1.;
    };
    // The new track takes on the old one's swing and lets go once it is alone.
    const int alone = joins[c.track].overlap;
    s.lean = [&](double b) { return (before-e.swing)*std::clamp((alone+8-b)/8,0.,1.); };
    e.score(s);
    s.bus();
    const double gain = db(target-lufs(s.L,s.R));
    for (int i=0; i<s.frames; ++i) {
        double g = gain*std::min(1.,(s.frames-1-i)/(1.5*rate));
        s.L[i] *= g; s.R[i] *= g;
    }
    return {std::move(s.L),std::move(s.R)};
}

inline void describe(std::ostream& out, const std::vector<Cue>& cues, int frames) {
    out.precision(10);
    out << "{\"title\":\"" << title << "\",\"bpm\":" << bpm << ",\"length\":" << frames*16/bar
        << ",\"seconds\":" << frames/rate << ",\"tracks\":[";
    const char* comma = "";
    for (auto& c : cues) {
        const Entry& e = tracks[c.track];
        out << comma << "\n{\"number\":" << c.track+1 << ",\"title\":\"" << e.title << "\",\"at\":" << c.at*16
            << ",\"start\":" << c.at*bar/rate << ",\"from\":0,\"to\":" << e.bars*16 << '}';
        comma = ",";
    }
    out << "\n],\"fades\":[";
    comma = "";
    for (auto& c : cues) for (const char* name : {"kick","shadow"}) {
        auto fade = [&](int at, int from, int to) {
            out << comma << "\n{\"number\":" << c.track+1 << ",\"channel\":\"" << name << "\",\"db\":[["
                << at*16-.12 << ',' << from << "],[" << at*16-.08 << ',' << to << "]]}";
            comma = ",";
        };
        if (c.in) fade(c.in,-90,0);
        if (c.out < tracks[c.track].bars) fade(c.out,0,-90);
    }
    out << "\n]}\n";
}

inline int length(const std::vector<Cue>& cues) {
    return int((cues.back().at+tracks[cues.back().track].bars)*bar+3*rate);
}
// The swing a track finds when it starts.
inline double before(const std::vector<Cue>& cues, size_t i) { return tracks[cues[i ? i-1 : 0].track].swing; }
inline void lay(Stem& out, const float* in, size_t count, const Cue& c) {
    const size_t at = std::llround(c.at*bar);
    for (size_t k=0; k<count && at+k<out.size(); ++k) out[at+k] += in[k];
}
inline void finish(Stem& L, Stem& R) {
    limit(L,R,target);
    const int frames = int(L.size());
    for (int i=0; i<frames; ++i) {
        double g = std::min({1.,i/48.,(frames-1-i)/(1.5*rate)});
        L[i] *= g; R[i] *= g;
    }
}
}
