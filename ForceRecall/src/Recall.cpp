#include "mpc_plugin.h"
#include <cmath>
#include <vector>

// Single frozen window. The capture switch pins the ring in place, so there is
// no multi-megabyte copy, disk access or worker contention in process().
class Recall final : public mpc::Plugin {
    struct Frame { float l, r; };
    std::vector<Frame> history;
    int dry, bars, hold, level;
    int write = 0, filled = 0, first = 0, length = 0;
    double rate = 0, tempo = 0, expected = 0, launch = 0;
    float direct = 1, gain = 0;
    bool tracking = false, previous = false;
    static mpc::PluginInfo info() {
        mpc::PluginInfo i;
        i.name = "Recall";
        i.vendor = "TROLLfx";
        i.uniqueId = MPC_FOURCC('T','R','c','1');
        i.version = 110;
        return i;
    }
public:
    Recall(): Plugin(info()) {
        dry = addParam(mpc::floatParam("dry","Direct",0,100,100,"%",0));
        bars = addParam(mpc::choiceParam("bars","Bars",{"1","2","4","8"},0));
        hold = addParam(mpc::boolParam("hold","Hold",false));
        level = addParam(mpc::floatParam("loop","Loop",0,100,50,"%",0));
    }
    void prepare(double hz, int) override {
        rate = hz;
        history.resize(hz >= 8000 && hz <= 96000 ? int(hz*36)+8 : 0);
        reset();
    }
    void reset() override {
        write = filled = length = 0;
        tracking = false;
        previous = getBool(hold);
        direct = get(dry)*.01f;
        gain = get(level)*.01f;
    }
    void process(mpc::ProcessContext& c) override {
        const auto& t = c.transport;
        const bool on = getBool(hold);
        const bool valid = !history.empty() && c.sampleRate == rate && t.valid &&
            t.playing && t.tempoValid && t.ppqValid && t.bpm >= 60 && t.bpm <= 240 &&
            t.ppqPos >= 0 && t.ppqPos < 1e8 &&
            t.timeSigNumerator == 4 && t.timeSigDenominator == 4;
        const double spq = valid ? rate * 60 / t.bpm : 1;
        const bool follow = valid && tracking && std::abs(tempo-t.bpm)<.0001 &&
                            std::abs(t.ppqPos-expected)*spq <= 2;
        if (!follow || (!on && previous)) {
            write = filled = length = 0;
            tempo = valid ? t.bpm : 0;
        }
        const int capacity = int(history.size());
        if (follow && on && !previous) {
            const double end = 4 * std::floor(t.ppqPos / 4);
            const int beats = 4 << getInt(bars);
            const int back = int(std::llround((t.ppqPos-end+beats)*spq));
            const int tail = int(std::llround((t.ppqPos-end)*spq));
            if (back <= filled && end >= beats) {
                first = (write + capacity - back) % capacity;
                length = back - tail;
                launch = end + 4;
                cycle = beats;
            }
        }
        previous = on;
        tracking = valid;
        expected = valid ? t.ppqPos + c.numFrames/spq : 0;
        const float targetDry = get(dry)*.01f, targetLoop = get(level)*.01f;
        // Round the start of each iteration independently to prevent drift.
        double start = launch;
        if (length && t.ppqPos >= launch)
            start += cycle * std::floor((t.ppqPos-launch)/cycle);
        int offset = length ? int(std::llround((start-t.ppqPos)*spq)) : 0;
        int next = length ? int(std::llround((start+cycle-t.ppqPos)*spq)) : 0;
        for (int i=0; i<c.numFrames; ++i) {
            Frame in{c.inputs[0][i], c.inputs[1][i]}, out{};
            if (valid && !length) {
                history[write] = in;
                if (++write == capacity) write = 0;
                if (filled < capacity) ++filled;
            }
            direct += .01f*(targetDry-direct);
            gain += .01f*(targetLoop-gain);
            if (length && i >= offset) {
                if (i >= next) {
                    offset = next;
                    start += cycle;
                    next = int(std::llround((start+cycle-t.ppqPos)*spq));
                }
                const int j = i-offset;
                if (j < length) {
                    const auto& f = history[(first+j)%capacity];
                    const float g = gain*std::min(1.f, std::min(j,length-1-j)/64.f);
                    out = {g*f.l,g*f.r};
                }
            }
            c.outputs[0][i] = in.l*direct + out.l;
            c.outputs[1][i] = in.r*direct + out.r;
        }
    }
private:
    int cycle = 4;
};
MPC_PLUGIN_ENTRY(Recall)
