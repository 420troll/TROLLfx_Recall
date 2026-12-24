#include "recall.hpp"
#include <cassert>
int main() {
    recall::Engine a(8000,120), b(8000,120);
    assert(!a.capture(0,1));
    for (int i=0;i<11*16000+200;++i) a.process({float(i),-float(i)});
    assert(a.capture(0,8));
    auto copy=a.grab(0);
    assert(copy.audio.front().left==48000 && copy.audio.back().right==-175999);
    assert(!a.capture(0,1));
    b.lock(1,true);
    assert(!b.drop(1,copy));
    b.lock(1,false);
    assert(b.drop(1,copy));
    copy.audio.clear();
    assert(b.process({}).left==48000);
    b.mute(1,true);
    assert(b.process({}).left==0);
    b.mute(1,false);
    assert(b.process({}).right==-48002);
    assert(b.undo() && !b.undo());
    assert(!a.drop(1,copy));
    recall::Engine c(48000,103);
    for (int i=0;i<111845;++i) c.process({});
    assert(c.capture(7,1));
    assert(!b.drop(0,c.grab(7)));
}
