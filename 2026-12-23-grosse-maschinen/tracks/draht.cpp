#include "../desk.h"

// A steel wire on a gourd plays a two-tone figure. Overdrive slowly turns it
// into a machine.
void draht(Song& s) {
    const double root = 30;
    s.hallTime = 2.8; s.roomTime = .6; s.echoLeft = 3; s.echoRight = 5; s.echoBack = .5; s.air = .03; s.grit = .15;

    Kick k; k.tune = hz(root)*1.03; k.drive = 2.9; k.click = .45; k.body = .12;
    Stem kick = s.kick(k,[](Step a) -> Note {
        if (in(a.b,{{47.75,48},{96,104},{111.5,112},{159.75,160}})) return {};
        if (a.i%4 == 0) return {a.i ? .96 : 1.};
        return {a.b>16 && a.i==3 && a.bar%2 ? .2 : 0};
    },[](Kick& v, double b) { v.top = line(b,{{0,900},{12,6500},{103,6500},{104,500},{111,1500},{112,7000}}); });
    s.put(kick,{.name="kick",.level=0});
    s.put(s.shadow(kick,86,2.2,.7),{.name="shadow",.level=-11});

    // Buzz, buzz, low, high. The stone presses the wire for the high tone.
    Wire w;
    Stem wire = s.play(w,[](Step a) -> Note {
        if (a.b >= 188) return {};
        const char* turn = a.bar%8==7 ? "tt.H.LtLtt.L.HtL" : a.bar%4==2 ? "tt.L.H.Htt.L.HH." : "tt.L.H..tt.L.HH.";
        char c = turn[a.i];
        if (c == '.') return {};
        double v = c=='t' ? .5+.2*a.luck(1) : .82+.18*a.luck(2);
        return {v,c=='H' ? 51. : 49.,1.8,c=='t' ? .06 : .95};
    },[](Wire& v, double b) {
        // The gourd opens against the body and closes away from it.
        v.mouth = 330*std::exp2(1.9*wave(b,1.5)+line(b,{{0,0},{88,.5},{104,1},{112,.6}}));
        v.shine = line(b,{{0,.25},{64,.6},{128,1}});
    },.002);
    Stem hot = wire;
    Song::drive(hot,7,1.2);
    Song::crush(hot,3,40,.5);
    s.sweep(hot,[](double b) { return line(b,{{40,300},{95,1400},{112,700},{152,3800},{188,400}})*std::exp2(.6*std::sin(tau*b/2.25)); },2.2);
    s.put(wire,{.name="wire",.level=-5,.gain=[](double b) { return db(line(b,{{0,-9},{60,-10},{95,-12},{96,-6},{111,-6},{112,-14},{160,-15},{176,-10},{188,-10}})); },
                .pan=-.12,.room=.3,.hall=[](double b) { return line(b,{{0,.25},{94,.12},{97,.55},{110,.4},{112,.1}}); },
                .echo=[](double b) { return line(b,{{0,.1},{96,.35},{112,.12}}); },.duck=.3,.low=95});
    s.put(hot,{.name="hot",.level=-8,.gain=[](double b) { return db(line(b,{{36,-60},{56,-19},{95,-13},{96,-40},{111,-30},{112,-11},{160,-9},{172,-16},{186,-60}})); },
               .pan=.1,.room=.12,.hall=.1,.echo=.2,.duck=.55,.low=160,.wide=.5});

    Fm b1; b1.index = 2.1; b1.drop = .05; b1.decay = .14; b1.drive = 2.4;
    s.put(s.play(b1,[&](Step a) -> Note {
        if (!in(a.b,{{16,47.75},{48,96},{112,180}})) return {};
        return {a.hit(".987.987.987.98a"),root+12+a.note(a.bar%4==3 ? "0000000000000z3" "0" : "0"),.7,.3+.4*wave(a.b,6)};
    }),{.name="bass",.level=0,.gain=[](double b) { return arrive(b,{16,48,64,112,156}); },.duck=.42,.low=60,
        .rest={{60,64},{79,80},{152,156}}});
    Sub low; low.fold = .4; low.body = .55; low.snap = .4;
    s.put(s.play(low,[&](Step a) -> Note {
        if (!in(a.b,{{16,47.75},{48,96},{104,180}})) return {};
        return {a.hit(".879.879.879.879"),root,.62};
    }),{.name="sub",.level=-.5,.gain=[](double b) { return arrive(b,{16,48,64,104,144}); },.duck=.5,.high=230,
        .rest={{60,64},{140,144}}});

    Shaker x; x.f = 4300; x.q = 1.8;
    s.put(s.play(x,[](Step a) -> Note {
        if (!in(a.b,{{8,96},{100,186}})) return {};
        return {a.hit("87.5.6.487.5.65.")*(.85+.15*a.luck(3)),0,1,.6};
    }),{.name="basket",.level=-10,.pan=-.4,.room=.22,.low=1200,
        .rest={{80,88},{128,136}}});

    Hat h; h.base = 338; h.grit = .62; h.open = .2;
    s.put(s.play(h,[](Step a) -> Note {
        if (!in(a.b,{{32,47.5},{48,95},{112,176}}) || (a.bar%16==15 && a.i>8)) return {};
        if (a.i%4 == 2) return {.92,0,1,.8};
        return {a.b<64 ? 0 : (a.i%4==0 ? .28 : .42)*(.6+.6*a.luck(4)),0,1,.05};
    }),{.name="hats",.level=-7,.pan=.1,.room=.06,.duck=.2,
        .rest={{72,76},{136,144},{159,160}}});

    Ride r; r.base = 392; r.ring = .5; r.bell = .7;
    s.put(s.play(r,[](Step a) -> Note { return {in(a.b,{{128,159.5},{160,172}}) ? a.hit("8...6...7...6...") : 0,0,1,.7}; }),
          {.name="ride",.level=-11,.pan=.3,.room=.1,.duck=.35,
        .rest={{144,148}}});

    Body skin(bodies::conga); skin.bend = .07;
    s.put(s.play(skin,[](Step a) -> Note {
        if (!in(a.b,{{24,96},{116,184}})) return {};
        return {a.hit("...5..8....5.87.")*.95,54+a.note("...7..0....7.03."),1,a.i==3 || a.i==11 ? .1 : .8};
    }),{.name="skin",.level=-6,.pan=.42,.room=.28,.duck=.2,.low=110,
        .rest={{40,48},{136,140}}});

    Body tube(bodies::pipe);
    s.put(s.play(tube,[](Step a) -> Note { return {in(a.b,{{72,96},{120,168}}) ? a.hit("7....4..6..")*.9 : 0,66+a.note("0....7..z.."),1,.5}; }),
          {.name="pipe",.level=-13,.pan=-.55,.room=.2,.hall=.15,.echo=.3,.low=200});

    Clap c; c.f = 980; c.tail = .07;
    s.put(s.play(c,[](Step a) -> Note { return {in(a.b,{{64,95},{112,168}}) ? a.hit("....8.......8...") : 0}; }),
          {.name="clap",.level=-10,.pan=-.05,.room=.3,.low=500,
        .rest={{88,92},{144,152}}});

    Drone d; d.root = hz(root+12); d.notes = {0,7.02,12.04,.06};
    s.put(s.play(d,[](Step) { return Note{}; },[](Drone& v, double b) { v.cut = 180+260*wave(b,8)+line(b,{{96,0},{111,700},{112,0}}); }),
          {.name="drone",.level=-8,.gain=[](double b) { return db(line(b,{{84,-60},{97,-18},{111,-13},{112,-24},{150,-22},{188,-60}})); },.hall=.4,.duck=.6,.low=80,.wide=.5});
}
