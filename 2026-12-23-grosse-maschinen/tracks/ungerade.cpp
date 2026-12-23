#include "../desk.h"

// Three gates count to three, five and seven. A glass marks the step where
// the five and the seven meet.
void ungerade(Song& s) {
    const double root = 33;
    s.roomSize = .3; s.roomTime = .32; s.hallTime = 4.4; s.hallTop = 7000; s.echoLeft = 5; s.echoRight = 7; s.echoBack = .4;

    Kick k; k.tune = hz(root)*.93; k.drive = 1.9; k.click = .6; k.body = .095; k.drop = .024;
    Stem kick = s.kick(k,[](Step a) -> Note {
        // Three bars in the piece count 3 3 3 3 4.
        if (a.bar==63 || a.bar==127 || a.bar==159) return {a.hit("9..9..9..9..9...")};
        return {a.i%4==0 ? 1. : 0};
    },[](Kick&, double) {});
    s.put(kick,{.name="kick",.level=0,.room=.03});

    Sub low; low.fold = .3; low.shape = 5; low.top = 260; low.body = 1; low.snap = .4;
    s.put(s.play(low,[&](Step a) -> Note {
        if (!in(a.b,{{16,184}})) return {};
        return {a.hit(a.bar%4==3 ? "..9...9...9..89." : "..9...9...9...9."),root+a.note(a.bar%16==15 ? "0000000000000zz0" : "0"),1.2};
    }),{.name="sub",.level=0,
        // Full weight in the bars that follow the counting kick.
        .gain=[](double b) { return in(b,{{64,72},{128,136},{160,168}}) ? 1 : arrive(b,{16,80,104,154}); },.duck=.45,
        .rest={{79,80},{100,104},{124,128},{152,154}}});

    auto decay = [](double b, double period) { return .06+.13*wave(b,period); };
    Gate five; five.shade = .7;
    s.put(s.play(five,[](Step a) -> Note { return {a.b<188 ? a.hit("9..6.")*(.85+.15*a.luck(1)) : 0,57+a.note("0..7."),1,.5}; },
        [=](Gate& v, double b) { v.fold = .7+line(b,{{0,.2},{80,1.8},{120,1},{160,3},{190,.4}})*wave(b,40); v.decay = decay(b,17); }),
        {.name="five",.level=-5,.pan=-.55,.room=.25,.hall=.1,.echo=.12,.duck=.25,.low=120,
        .rest={{72,80},{144,148}}});
    Gate seven; seven.shade = .3;
    s.put(s.play(seven,[](Step a) -> Note { return {in(a.b,{{24,192}}) ? a.hit("8...5.7")*(.85+.15*a.luck(2)) : 0,69+a.note("1...8.3"),1,.4}; },
        [=](Gate& v, double b) { v.fold = .6+2.2*wave(b,28); v.decay = decay(b,23); }),
        {.name="seven",.level=-7,.pan=.55,.room=.25,.hall=.14,.echo=.15,.duck=.2,.low=200,
        .rest={{56,64},{112,120},{160,164}}});
    Gate three; three.shade = 1;
    s.put(s.play(three,[](Step a) -> Note { return {in(a.b,{{48,176}}) ? a.hit("7..")*(a.i%4 ? 1 : .4) : 0,45+a.note("0..z.....3.."),1,.7}; },
        [=](Gate& v, double b) { v.fold = 1.2+1.4*wave(b,19); v.decay = decay(b,31); }),
        {.name="three",.level=-7,.room=.12,.duck=.5,.low=80,
        .rest={{88,96},{136,144}}});

    Body glass(bodies::glass); glass.soften = 9000;
    s.put(s.play(glass,[](Step a) -> Note {
        if (a.b<32 || a.n%35) return {};
        return {.8,81+(a.n%105==0 ? 7. : a.n%70==0 ? 1. : 0),1,1};
    }),{.name="glass",.level=-9,.pan=[](double b) { return .5*std::sin(tau*b/8.75); },.hall=.7,.echo=.4,.low=500});

    Body stick(bodies::clave);
    s.put(s.play(stick,[](Step a) -> Note { return {in(a.b,{{32,180}}) ? a.hit("...7..5....7....") : 0,98,1,.6}; }),
          {.name="stick",.level=-11,.pan=.2,.room=.35,
        .rest={{48,56},{96,108},{140,152}}});

    Hat h; h.base = 402; h.grit = .3; h.shut = .024; h.band = 9800; h.floor = 7600;
    s.put(s.play(h,[](Step a) -> Note {
        if (!in(a.b,{{40,176}})) return {};
        double ghost = a.b<72 ? 0 : .2+.3*a.luck(3);
        return {std::max(a.hit("..8...8...8...86"),a.i%2 ? ghost : 0),0,1,a.i==14 && a.bar%8==7 ? .8 : .15};
    }),{.name="hats",.level=-8,.pan=-.1,.room=.05,.duck=.15,
        .rest={{64,72},{104,112},{127,128},{156,160}}});

    Shaker g; g.f = 8200; g.q = 1.6;
    s.put(s.play(g,[](Step a) -> Note { return {in(a.b,{{88,168}}) ? a.hit("5738")*.9 : 0,0,1,.15}; }),
          {.name="shaker",.level=-13,.pan=.3,.room=.08,.low=3000});

    // Eleven steps of thin metal under the last third.
    Body iron(bodies::anvil); iron.choke = .15;
    s.put(s.play(iron,[](Step a) -> Note { return {in(a.b,{{104,184}}) ? a.hit("6..4...5.3.") : 0,76+a.note("0..5...1.8."),1,.25}; }),
          {.name="iron",.level=-11,.gain=[](double b) { return db(line(b,{{104,-34},{136,-17},{170,-17},{184,-34}})); },.pan=-.3,.room=.2,.hall=.1,.low=600});

    Air bed; bed.dust = .15; bed.wind = .3;
    Stem breath = s.play(bed,[](Step) { return Note{}; },[](Air& v, double b) { v.f = 2400+1800*wave(b,35*.0625*8); });
    s.chop(breath,"..3...3...3...35",.6);
    s.put(breath,{.name="breath",.level=-16,.room=.1,.wide=.7,});
}
