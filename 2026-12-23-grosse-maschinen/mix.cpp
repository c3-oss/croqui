#include "set.h"
#include "spectrum.h"
#include <future>

int main(int argc, char** argv) try {
    if (argc<2 || argc>4) throw std::runtime_error("Usage: mix set.wav [mix.json [mix.bin]]");
    const auto cues = set::plan();
    std::vector<std::future<set::Render>> parts;
    for (size_t i=0; i<cues.size(); ++i)
        parts.push_back(std::async(std::launch::async,[&cues,i] { return set::perform(cues[i],set::before(cues,i)); }));
    const int frames = set::length(cues);
    Stem L(frames,0), R(frames,0);
    for (size_t i=0; i<cues.size(); ++i) {
        const set::Render t = parts[i].get();
        set::lay(L,t.L.data(),t.L.size(),cues[i]); set::lay(R,t.R.data(),t.R.size(),cues[i]);
        int s = int(cues[i].at*set::bar/rate);
        std::fprintf(stderr,"%2d:%02d  %s\n",s/60,s%60,tracks[cues[i].track].title);
    }
    set::finish(L,R);
    inspect("Nonstop",L,R);
    save(argv[1],L,R,0,frames);
    if (argc > 2) { auto out = create(argv[2]); set::describe(out,cues,frames); }
    if (argc > 3) { auto out = create(argv[3]); write(out,analyze(L,R,set::bar/64)); }
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
