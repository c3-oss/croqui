#include "../desk.h"

// A friction drum complains over a samba section locked to four on the floor.
void knurren(Song& s) {
    const double root = 31;
    s.roomTime = .42; s.roomSize = .38; s.hallTime = 2.2; s.echoLeft = 3; s.echoRight = 3; s.echoBack = .42; s.air = .05;

    Kick k; k.tune = hz(root); k.drive = 2.6; k.click = .5; k.body = .115; k.sweep = 4.8;
    Stem kick = s.kick(k,[](Step a) -> Note {
        if (in(a.b,{{31.75,32},{120,128},{167.5,168}})) return {};
        if (a.i%4 == 0) return {a.i%8 ? .95 : 1.};
        return {a.b>32 && a.bar%4==1 && a.i==15 ? .7 : a.i==7 && a.bar%2 ? .18 : 0};
    },[](Kick&, double) {});
    s.put(kick,{.name="kick",.level=0});
    s.put(s.shadow(kick,80,2,.6),{.name="shadow",.level=-13});

    // Square wave with a hard front. It stays off the beat.
    Mono m; m.wave = 1; m.res = .38; m.env = 2.4; m.decay = .07; m.push = 2.4; m.accent = .4;
    Stem bass = s.play(m,[&](Step a) -> Note {
        if (!in(a.b,{{16,31.75},{32,120},{132,172}})) return {};
        bool turn = a.bar%4 == 3;
        return {a.hit(turn ? "..97..9..8..9.97" : "..97..8...9..8.6"),root+12+a.note(turn ? "..00..3..0..1.0z" : "..00..0...0..z.0"),.65};
    },[](Mono& v, double b) { v.cut = 170+230*wave(b,14)+line(b,{{148,0},{167,500},{168,120}}); });
    Song::drive(bass,2.4,.5);
    s.put(bass,{.name="bass",.level=-2,.gain=[](double b) { return arrive(b,{16,32,80,96,132,152}); },.room=.04,.duck=.45,.low=55,
        .rest={{76,80},{92,96},{148,152}}});
    Sub low; low.fold = .4; low.body = .6; low.snap = .4;
    s.put(s.play(low,[&](Step a) -> Note {
        if (!in(a.b,{{16,31.75},{32,120},{128,172}})) return {};
        return {a.hit("..9...9...9...9."),root,1.3};
    }),{.name="sub",.level=-2,.gain=[](double b) { return arrive(b,{16,32,96,128,160}); },.duck=.5,.high=260,
        .rest={{92,96},{156,160}}});

    Body tick(bodies::tamborim); tick.dust = .7; tick.gain = 1.4;
    s.put(s.play(tick,[](Step a) -> Note {
        if (!in(a.b,{{0,119.5},{120,180}})) return {};
        bool flip = in(a.b,{{72,88},{148,160}});
        double v = a.hit(flip ? "8.88.8.8.88.8.8." : "8.8.88.8.8.8.88.");
        if (v == 0 && a.b>40) v = .16*(a.luck(1)>.4);
        return {v*(.8+.2*a.luck(2)),79+(a.i%4==0 ? .4 : 0),1,v>.5 ? .8 : .2};
    },[](Body&, double) {},.003),{.name="tamborim",.level=-4,.gain=[](double b) { return db(line(b,{{0,-22},{16,-13},{119,-14},{120,-8},{127,-8},{128,-14},{180,-15}})); },
        .pan=-.38,.room=.3,.hall=.05,.low=350,
        .rest={{48,56},{104,108},{152,156}}});

    Body big(bodies::tom); big.bend = .3; big.soften = 2600;
    s.put(s.play(big,[&](Step a) -> Note {
        if (!in(a.b,{{8,31.75},{32,176}})) return {};
        bool solo = in(a.b,{{120,128}});
        return {a.hit(solo ? "....8..69...8.79" : "......7...8...6."),root+12+a.note(solo ? "....0..70...0.70" : "......0...5...0."),1,.8};
    }),{.name="surdo",.level=-3,.gain=[](double b) { return db(line(b,{{119,-12},{120,-5},{127,-5},{128,-12}})); },.pan=.15,.room=.25,.duck=.4,.low=60,
        .rest={{56,64},{110,112}}});

    Shaker g; g.f = 7000; g.q = 1.1;
    s.put(s.play(g,[](Step a) -> Note {
        if (!in(a.b,{{24,176}})) return {};
        return {a.hit("9458")*(.88+.12*a.luck(3)),0,1,.25};
    },[](Shaker&, double) {},.002),{.name="shaker",.level=-10,.pan=.4,.room=.12,.low=2500,
        .rest={{96,104},{160,164}}});

    Hat h; h.grit = .72; h.open = .26; h.band = 7900; h.floor = 5200;
    s.put(s.play(h,[](Step a) -> Note {
        if (!in(a.b,{{32,119.5},{128,168}})) return {};
        if (a.i%4 == 2) return {a.i==14 && a.bar%4==3 ? 0 : .95,0,1,.95};
        return {a.i%4==3 && a.bar%2 ? .4 : 0,0,1,.1};
    }),{.name="hats",.level=-8,.pan=-.06,.room=.08,.duck=.3,
        .rest={{64,68},{95,96},{144,152}}});

    Snare n; n.wires = .7; n.tail = .05;
    s.put(s.play(n,[](Step a) -> Note {
        if (!in(a.b,{{56,119},{136,168}})) return {};
        return {a.hit(a.bar%2 ? "....7..2.2..7..3" : "....7....2..7.2.")};
    }),{.name="snare",.level=-9,.pan=.05,.room=.28,.low=180,
        .rest={{80,88},{140,144}}});

    Cuica q;
    Stem cry = s.play(q,[](Step a) -> Note {
        if (!in(a.b,{{20,118},{122,127},{132,178}})) return {};
        // Twenty-four steps against sixteen, with some answers left out.
        double v = a.hit("7.5.......8..6....5.7...");
        if (a.luck(4) < line(a.b,{{20,.6},{56,.25},{112,.1},{132,.4},{168,.05},{178,.5}})) return {};
        bool up = a.luck(5) > .45;
        return {v,(up ? 69. : 74.)+a.note("0.3.......7..5....3.0..."),1.3+1.4*a.luck(6),up ? .8 : .22};
    },[](Cuica&, double) {},.004);
    Song::drive(cry,2.2,.4);
    s.put(cry,{.name="cuica",.level=-4,.pan=[](double b) { return .3*std::sin(tau*b/7); },.room=.18,.hall=.16,
               .echo=[](double b) { return line(b,{{20,.4},{76,.18},{168,.3},{178,.6}}); },.duck=.25,.low=260,
        .rest={{84,92}}});

    // Four strings comp for the drum. They keep off the downbeat and scratch
    // between chords. The top string climbs a semitone at the end of a phrase.
    // After the break they come back muted, under the bass and the friction drum.
    Strum v;
    Stem comp = s.play(v,[](Step a) -> Note {
        if (!in(a.b,{{16,119.5},{124,180}})) return {};
        double chord = a.b<32 || in(a.b,{{124,128}}) ? 0 : a.hit(a.bar%2 ? "...8..8..8...87." : "...8..8....8..9.");
        if (chord > 0) return {chord,55.+(a.bar%8==7 && a.i>8 ? 1 : 0),1,line(a.b,{{32,.3},{72,.6},{119,.85},{124,.3},{180,.3}})};
        return {a.i%4==0 ? 0 : .2+.2*a.luck(7),55,1,.05};
    },[](Strum& v, double b) {
        bool lean = int(b)%8 >= (b<128 ? 6 : 4);
        v.notes[3] = lean ? 13 : 12.06;
        v.bright = .35+.4*wave(b,18);
    },.002);
    Song::drive(comp,2.6);
    s.sweep(comp,[](double b) { return line(b,{{16,700},{56,1500},{112,3400},{119,5200},{124,900},{132,1400},{164,2200},{180,600}})*std::exp2(.4*std::sin(tau*b/5)); },1.1);
    s.put(comp,{.name="comp",.level=-6.8,.gain=[](double b) { return db(line(b,{{16,-9},{32,-3},{56,0},{120,0},{124,-7},{132,-3},{168,-3},{180,-8}})); },
                .pan=.24,.room=.2,.hall=.08,.echo=[](double b) { return int(b)%8==7 ? .35 : .07; },.duck=.3,.low=170,.wide=.45,
        .rest={{112,116},{140,144}}});

    // Two bells, a semitone apart from the chord, on a cycle of forty-four steps.
    Body cup(bodies::agogo); cup.soften = 7000;
    s.put(s.play(cup,[](Step a) -> Note {
        if (!in(a.b,{{48,120},{132,176}})) return {};
        int k = a.n%44;
        return {k==7 ? .9 : k==10 ? .6 : k==29 ? .8 : 0,k==29 ? 86. : k==10 ? 85. : 80.,1,1};
    }),{.name="cup",.level=-9,.pan=[](double b) { return -.5*std::sin(tau*b/11); },.room=.15,.hall=.5,.echo=.35,.low=500});

    Drone d; d.root = hz(root+12); d.notes = {0,.1,6.03,12.08};
    Stem hum = s.play(d,[](Step) { return Note{}; },[](Drone& v, double b) { v.cut = 260+700*std::pow(wave(b,12),2); });
    s.phaser(hum,9);
    s.put(hum,{.name="hum",.level=-7,.gain=[](double b) { return db(line(b,{{24,-40},{40,-5},{56,-2},{119.9,0},{120,-40},{128,-40},{132,-3},{162,0},{168,-4},{184,-40}})); },
               .hall=.2,.duck=.65,.low=120,.wide=.6});
}
