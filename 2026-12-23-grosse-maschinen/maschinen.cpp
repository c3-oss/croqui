#include "album.h"
#include "spectrum.h"

int main(int argc, char** argv) try {
    std::string mode = argc>1 ? argv[1] : "";
    if (argc==2 && mode=="list") {
        int n = 0;
        for (auto& e : tracks)
            std::cout << ++n << '\t' << e.title << '\t' << e.bpm << '\t' << e.bars << '\n';
        return 0;
    }
    int id = argc==3 || argc==4 ? std::atoi(argv[1]) : 0;
    if (id<1 || id>int(std::size(tracks)))
        throw std::runtime_error("Usage: maschinen list | maschinen NUMBER track.wav [excerpt.wav]");
    const Entry& e = tracks[id-1];
    Song s(e.bpm,e.swing,e.bars);
    s.seed = e.seed*374761393u;
    const char* notes = std::getenv("MASCHINEN_SCORE"), * look = std::getenv("MASCHINEN_SPECTRUM");
    s.tracing = notes;
    e.score(s);
    s.finish(target);
    if (notes) { auto out = create(notes); s.writeScore(e.title,out); }
    if (look) { auto out = create(look); write(out,analyze(s.L,s.R,s.step/4)); }
    inspect(e.title,s.L,s.R);
    save(argv[2],s.L,s.R,0,s.frames);
    if (argc == 4) save(argv[3],s.L,s.R,int(e.preview*s.bar),int(16*s.bar));
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
