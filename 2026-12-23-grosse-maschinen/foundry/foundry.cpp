// The same music, made inside a browser. Each worker runs one of these: a
// track, one of the four parts of the nonstop mix, or the join of those parts.
#include "../set.h"
#include "../spectrum.h"
#include <emscripten.h>

EM_JS(void, tell, (const char* what), { Module.tell(UTF8ToString(what)); });

namespace {
Stem L, R;
std::vector<uint8_t> look, row;
std::vector<set::Cue> cues;
Song* song = nullptr;

// Told after every channel. The row is that channel's level in each bar.
void heard(const char* name) {
    row.clear();
    if (song && !song->traces.empty()) {
        auto& level = song->traces.back().level;
        for (size_t b=0; b<level.size()/64; ++b) row.push_back(*std::max_element(&level[64*b],&level[64*b]+64));
    }
    tell(name);
}
}

extern "C" {
EMSCRIPTEN_KEEPALIVE int track(int number) {
    const Entry& e = tracks[number-1];
    Song s(e.bpm,e.swing,e.bars);
    song = &s;
    s.seed = e.seed*374761393u;
    s.tracing = true;
    s.heard = heard;
    e.score(s);
    tell("+bus");
    s.bus();
    for (Stem* x : {&s.roomL,&s.roomR,&s.hallL,&s.hallR,&s.echoL,&s.echoR,&s.key}) Stem().swap(*x);
    tell("+limiter");
    limit(s.L,s.R,target);
    s.close();
    inspect(e.title,s.L,s.R);
    tell("+spectrum");
    look = analyze(s.L,s.R,s.step/4);
    L = std::move(s.L); R = std::move(s.R);
    song = nullptr;
    return int(L.size());
}
EMSCRIPTEN_KEEPALIVE int part(int i) {
    cues = set::plan();
    set::Render r = set::perform(cues[i],set::before(cues,i),heard);
    L = std::move(r.L); R = std::move(r.R);
    return int(L.size());
}
// The parts arrive one channel at a time through a loan of memory.
EMSCRIPTEN_KEEPALIVE int begin() {
    cues = set::plan();
    L.assign(set::length(cues),0); R.assign(set::length(cues),0);
    return int(L.size());
}
EMSCRIPTEN_KEEPALIVE int begun() { return int(L.size()); }
EMSCRIPTEN_KEEPALIVE float* lend(int count) { return new float[count]; }
EMSCRIPTEN_KEEPALIVE void lay(float* loan, int count, int i, int side) {
    set::lay(side ? R : L,loan,count,cues[i]);
    delete[] loan;
}
EMSCRIPTEN_KEEPALIVE void join() {
    tell("+limiter");
    set::finish(L,R);
    inspect("Nonstop",L,R);
    tell("+spectrum");
    look = analyze(L,R,set::bar/64);
}
EMSCRIPTEN_KEEPALIVE const float* left() { return L.data(); }
EMSCRIPTEN_KEEPALIVE const float* right() { return R.data(); }
// The sum so far of a track in the making.
EMSCRIPTEN_KEEPALIVE const float* sum() { return song ? song->L.data() : L.data(); }
EMSCRIPTEN_KEEPALIVE const uint8_t* spectrum() { return look.data(); }
EMSCRIPTEN_KEEPALIVE int spectrumSize() { return int(look.size()); }
EMSCRIPTEN_KEEPALIVE const uint8_t* levels() { return row.data(); }
EMSCRIPTEN_KEEPALIVE int levelsSize() { return int(row.size()); }
}
