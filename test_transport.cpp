// Build separately from the plugin with -I/path/to/sdk/framework.
#include "ForceRecall/src/Recall.cpp"
#include <cassert>
#include <iostream>

static void verify(int rate, int bpm, int choice, int block) {
    Recall plugin;
    plugin.set(0,0);
    plugin.set(1,float(choice));
    plugin.set(3,100);
    plugin.prepare(rate,block);
    const double bar = rate*240.0/bpm;
    auto boundary = [=](int b){ return int(std::llround(b*bar)); };
    const int count = 1 << choice;
    // Exceed the full ring. Choose a non-block-aligned bar, then trigger mid-bar.
    const int done = 42;
    const int trigger = boundary(done)+int(bar*.27);
    const int launch = boundary(done+1);
    const int end = boundary(done+1+count*3);
    std::vector<float> l(block), r(block);
    float* buffers[] = {l.data(), r.data()};
    mpc::ProcessContext c{};
    c.inputs = buffers;
    c.outputs = buffers;
    c.numInputs = c.numOutputs = 2;
    c.sampleRate = rate;
    auto& t = c.transport;
    t.valid = t.playing = t.ppqValid = t.tempoValid = true;
    t.bpm = bpm;
    int samples = 0;
    for (int pos=0;pos<end;pos+=block) {
        c.numFrames = std::min(block,end-pos);
        t.ppqPos = pos*4.0/bar;
        if (pos >= trigger) plugin.set(2,1);
        for (int j=0;j<c.numFrames;++j) {
            const int p = pos+j;
            // Frame tags identify the original bar and stereo orientation.
            int tag = 0;
            for (int b=done-count;b<done;++b)
                if (p>=boundary(b) && p<boundary(b+1)) tag = b+1;
            l[j] = tag/128.f;
            r[j] = -l[j];
        }
        plugin.process(c);
        for (int j=0;j<c.numFrames;++j) {
            const int p = pos+j;
            if (p<=launch) assert(l[j]==0 && r[j]==0);
            if (p==launch+1) assert(l[j]>0);
            if (p<launch) continue;
            int b=done+1;
            while (p>=boundary(b+1)) ++b;
            if (p-boundary(b)<70 || boundary(b+1)-p<70) continue;
            const float expected = (done-count+1+(b-done-1)%count)/128.f;
            assert(l[j]==expected && r[j]==-expected);
            ++samples;
        }
    }
    assert(samples>0);
    // Missing PPQ invalidates the loop even if Hold remains on.
    c.numFrames=block;
    for(int pass=0;pass<2;++pass) {
        t.ppqPos = (end+pass*block)*4.0/bar;
        t.ppqValid = pass!=0;
        plugin.process(c);
        for(int i=0;i<block;++i) assert(l[i]==0 && r[i]==0);
    }
}
int main() {
    verify(44100,103,0,128);
    verify(48000,103,1,257);
    verify(44100,103,2,511);
    verify(48000,60,3,512);
    std::cout<<"PASS: hold, launch, ring wrap, in-place stereo, repeats and missing PPQ\n";
}
