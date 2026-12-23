#include "../desk.h"

// A throat repeats five vowels over sixteen steps. A higher one answers
// every twelve.
void gebet(Song& s) {
    const double root = 27;
    s.hallSize = 1.6; s.hallTime = 5.4; s.hallTop = 4200; s.echoLeft = 6; s.echoRight = 3; s.echoBack = .5; s.warmth = .08;

    Kick k; k.tune = 46; k.drive = 2.9; k.click = .3; k.body = .14; k.top = 4600;
    Stem kick = s.kick(k,[](Step a) -> Note {
        if (in(a.b,{{47.5,48},{151.5,152}})) return {};
        // Two heartbeats a bar while the voices gather.
        if (in(a.b,{{64,78}})) return {a.i==0 ? .9 : a.i==3 ? .62 : 0};
        if (in(a.b,{{78,80}})) return {a.i%8==0 ? .9 : 0};
        return {a.i%4==0 ? 1. : a.i==6 && a.bar%4==3 ? .2 : 0};
    },[](Kick&, double) {});
    s.put(kick,{.name="kick",.level=0});
    s.put(s.shadow(kick,[](double b) { return 70+22*wave(b,16); },2.6,1),{.name="shadow",.level=-9,
        // The rumble makes room while the bass plays.
        .gain=[](double b) { return in(b,{{12,47.5},{48,60},{80,116},{120,142},{144,168},{170,184}}) ? db(-5) : 1; }});

    Sub low; low.fold = .9; low.shape = 2; low.body = .9; low.snap = .5;
    s.put(s.play(low,[&](Step a) -> Note {
        if (!in(a.b,{{12,47.5},{48,64},{80,184}})) return {};
        return {a.hit("..9..8....9..8.7"),root+a.note(a.bar%4==3 ? "..0..0....3..1.0" : "0"),1.4};
    }),{.name="sub",.level=-.5,.gain=[](double b) { return arrive(b,{12,48,80,120,144,170}); },.duck=.5,
        .rest={{60,64},{116,120},{142,144},{168,170}}});

    constexpr double vowels[] = {.24,.5,.3,.74,.42};
    Throat t; t.grit = 1.8; t.breath = .16; t.turn = .16;
    Stem chant = s.play(t,[&](Step a) -> Note {
        if (a.b >= 188) return {};
        double v = a.hit(a.bar%4==3 ? "9...6..8..7.6.5." : "9...6..8...6....");
        if (a.b<16 && a.i>4) v = 0;
        return {v,root+12+a.note(a.bar%4==3 ? "0...0..3..1.0.z." : "0...0..3...1...."),2.2,vowels[(a.n/4)%5],1,a.i==7};
    },[](Throat& v, double b) { v.breath = .1+.25*wave(b,22); },.003);
    Song::drive(chant,2.6,.5);
    s.sweep(chant,[](double b) { return line(b,{{0,380},{24,900},{48,2600},{64,1500},{79,5200},{80,1800},{136,4200},{188,420}}); },.9);
    s.put(chant,{.name="chant",.level=-1,.gain=[](double b) { return db(line(b,{{0,-15},{24,-10},{64,-9},{79,-5},{80,-10},{188,-12}})); },.pan=-.15,.room=.12,
                 .hall=[](double b) { return line(b,{{0,.5},{32,.22},{62,.2},{66,.7},{78,.6},{80,.18},{188,.7}}); },.echo=.1,.duck=.35,.low=75,.wide=.35,
        .rest={{111,112},{158,160}}});

    Throat u; u.grit = 2.4; u.breath = .3; u.turn = -.22;
    Stem reply = s.play(u,[&](Step a) -> Note {
        if (!in(a.b,{{32,188}})) return {};
        double v = a.hit("......7..5..");
        if (a.luck(1) < .2) return {};
        return {v,root+24+a.note("......0..7.."),a.i%3 ? .7 : 1.3,a.luck(2)*.7+.2,a.b>48 && a.luck(3)>.86 ? 3 : 1};
    });
    Song::drive(reply,3,.8);
    Song::crush(reply,4,60,.5);
    s.put(reply,{.name="reply",.level=-8,.pan=.4,.room=.15,.hall=.3,.echo=[](double b) { return .15+.3*wave(b,24); },.duck=.3,.low=220,
        .rest={{100,104},{148,156}}});

    Body bell(bodies::agogo);
    s.put(s.play(bell,[](Step a) -> Note {
        if (!in(a.b,{{24,64},{72,180}})) return {};
        return {a.hit("8.7.76.8.7.76.7.")*(.85+.15*a.luck(4)),76+a.note("7.7.00.7.7.00.0."),1,.45};
    },[](Body&, double) {},.002),{.name="bell",.level=-13,.pan=.5,.room=.22,.hall=.16,.low=600,
        .rest={{88,96},{120,132}}});

    Body skin(bodies::conga); skin.bend = .1; skin.gain = 1.2;
    s.put(s.play(skin,[](Step a) -> Note {
        if (!in(a.b,{{8,47.5},{48,64},{68,184}})) return {};
        double v = a.hit("9..65.8..9.65.86");
        if (v == 0) v = .2*(a.luck(5)>.35);
        return {v,48+a.note("0..57.0..0.57.35"),1,v<.3 ? .05 : a.i==3 || a.i==11 ? .25 : .85};
    },[](Body&, double) {},.003),{.name="skin",.level=-7,.pan=-.35,.room=.3,.hall=.08,.duck=.3,.low=100,
        .rest={{40,44},{104,112},{136,140}}});

    Shaker g; g.f = 4700; g.q = 1.5;
    s.put(s.play(g,[](Step a) -> Note { return {in(a.b,{{16,64},{80,180}}) ? a.hit("8.548.548.548.57")*.9 : 0,0,1,.7}; }),
          {.name="shaker",.level=-12,.pan=.25,.room=.2,.low=1500,
        .rest={{92,100},{132,136}}});

    Hat h; h.grit = .45; h.open = .16; h.base = 300;
    s.put(s.play(h,[](Step a) -> Note { return {in(a.b,{{40,47},{48,63},{80,176}}) ? a.hit(a.b<104 ? "..8...8...8...8." : "4.834.834.834.86") : 0,0,1,a.i%4==2 ? .75 : .1}; }),
          {.name="hats",.level=-8,.pan=-.05,.room=.07,.duck=.25,
        .rest={{56,60},{96,104},{128,132},{160,168}}});

    Air lungs; lungs.dust = 0; lungs.hiss = .2; lungs.wind = 1.4;
    Stem breath = s.play(lungs,[](Step) { return Note{}; },[](Air& v, double b) { v.f = 600+1400*wave(b,2); });
    // The underscores are gusts between the rising steps.
    s.chop(breath,"....3_5_7___........2_4_6_8_9_..",1);
    s.put(breath,{.name="breath",.level=-12,.gain=[](double b) { return db(line(b,{{0,-10},{58,-13},{68,-5},{80,-15},{188,-8}})); },.pan=.1,.hall=.4,.duck=.3,.wide=.6});

    Drone d; d.root = hz(root+12); d.notes = {0,7.03,12.05,.05};
    s.put(s.play(d,[](Step) { return Note{}; },[](Drone& v, double b) { v.cut = 170+190*wave(b,10)+line(b,{{64,0},{79,420},{80,0}}); }),
          {.name="organ",.level=-8,.gain=[](double b) { return db(line(b,{{16,-60},{36,-22},{63,-20},{78,-13},{80,-23},{180,-22},{192,-60}})); },.hall=.4,.duck=.65,.low=80,.wide=.5});
}
