#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace recall {
struct Frame { float left{}, right{}; };
struct Loop {
    int rate{}, bpm{}, bars{};
    std::vector<Frame> audio;
};

// Single-threaded reference model. Capture and drop allocate, render does not.
class Engine {
    using Count = std::uint64_t;
    int rate, bpm;
    Count position{};
    std::vector<Frame> history;
    struct Slot { Loop loop; bool locked{}, muted{}; };
    std::array<Slot,8> bank{};
    std::vector<unsigned> commits;
    Count boundary(Count bar) const {
        return (bar * rate * 240 + bpm/2) / bpm;
    }
    Count completed() const {
        Count bar = position * bpm / (240ULL * rate);
        return bar + (boundary(bar+1) <= position);
    }
    static bool valid(int bars) {
        return bars==1 || bars==2 || bars==4 || bars==8;
    }
public:
    Engine(int hz, int tempo): rate(hz), bpm(tempo) {
        if (hz<8000 || hz>96000 || tempo<40 || tempo>300)
            throw std::invalid_argument("Unsupported rate or BPM");
        history.resize(boundary(9)+1);
    }
    void lock(unsigned i,bool on) { bank.at(i).locked=on; }
    void mute(unsigned i,bool on) { bank.at(i).muted=on; }
    Loop grab(unsigned i) const { return bank.at(i).loop; }
    bool drop(unsigned i,const Loop& clip) {
        auto& slot=bank.at(i);
        if (slot.locked || !slot.loop.audio.empty() || !valid(clip.bars)
            || clip.rate!=rate || clip.bpm!=bpm
            || std::abs(double(clip.audio.size())-boundary(clip.bars))>1) return false;
        slot.loop=clip;
        commits.push_back(i);
        return true;
    }
    bool capture(unsigned i,int bars) {
        auto end=completed();
        if (!valid(bars) || end<Count(bars)) return false;
        Loop clip{rate,bpm,bars,{}};
        auto first=boundary(end-bars), last=boundary(end);
        clip.audio.reserve(last-first);
        for(auto t=first;t<last;++t) clip.audio.push_back(history[t%history.size()]);
        return drop(i,clip);
    }
    bool undo() {
        if (commits.empty() || bank[commits.back()].locked) return false;
        bank[commits.back()]={};
        commits.pop_back();
        return true;
    }
    Frame process(Frame input) {
        history[position%history.size()]=input;
        Frame mix{};
        auto bar=completed();
        for(const auto& slot:bank) {
            const auto& clip=slot.loop;
            if(slot.muted || clip.audio.empty()) continue;
            // Re-anchor each cycle to the absolute grid at fractional bar lengths.
            auto phase=position-boundary(bar-bar%clip.bars);
            auto f=clip.audio[phase%clip.audio.size()];
            mix.left+=f.left;
            mix.right+=f.right;
        }
        ++position;
        return mix; // Wet sum, host supplies dry monitoring and headroom.
    }
};
}
